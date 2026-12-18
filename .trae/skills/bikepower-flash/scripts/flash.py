#!/usr/bin/env python3
"""BikePower C 固件自动刷写（esptool 优先）。

流程：读取 Pages 固件索引 -> 下载并核对 SHA256 -> 自动扫描串口并探测 ESP32-C3
-> 从 0x0 全量写入 -> verify_flash 回读校验 -> 硬复位。

用法：
  python3 flash.py --dry-run     # 只下载校验、列串口、打印计划，不打开串口
  python3 flash.py               # 自动扫描串口并完成刷写
  python3 flash.py --json        # stdout 输出单个 JSON 对象，进度日志走 stderr

退出码见 ExitCode。脚本只依赖 Python 标准库与 esptool（含 pyserial）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple


DEFAULT_BASE_URL = "https://mengen-ink.github.io/bikepower-c/"
DEFAULT_BOARD = "generic-c3"
DEFAULT_BAUD = 460800
FALLBACK_BAUD = 115200
TARGET_CHIP = "esp32c3"
TARGET_CHIP_NAME = "ESP32-C3"
FLASH_OFFSET = "0x0"
FLASH_ARGS = ("--flash_mode", "dio", "--flash_freq", "80m", "--flash_size", "4MB")
MAX_FIRMWARE_BYTES = 4 * 1024 * 1024
USER_AGENT = "bikepower-flash-skill/1.0"

SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
FIRMWARE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]*\.bin$")
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

INDEX_TIMEOUT = 30
DOWNLOAD_TIMEOUT = 180
PROBE_TIMEOUT = 30
WRITE_TIMEOUT = 240
VERIFY_TIMEOUT = 240

GONE_PATTERNS = (
    "no such file or directory",
    "filenotfounderror",
    "cannot find the file",
    "找不到指定的文件",
    "errno 2",
)
BUSY_PATTERNS = (
    "could not open port",
    "permissionerror",
    "permission denied",
    "access is denied",
    "resource busy",
    "errno 16",
    "device or resource busy",
    "being used by another",
    "port is busy",
    "could not exclusively lock port",
    "拒绝访问",
    "被占用",
)
TOOL_PATTERNS = ("invalid choice", "no module named esptool", "usage: esptool")
WRONG_CHIP_PATTERNS = ("wrong --chip", "not esp32-c3")
HANDSHAKE_PATTERNS = (
    "failed to connect",
    "no serial data received",
    "timed out",
    "timeout",
    "invalid head of packet",
    "wrong boot mode",
    "failed to sync",
    "could not sync",
    "serial data stream stopped",
    "serial noise",
)

VIRTUAL_PORT_HINTS = ("bluetooth", "incoming-port", "debug-console", "rfcomm", "wlan-debug")
USB_VID_SCORES = {0x303A: 60, 0x10C4: 50, 0x1A86: 50, 0x0403: 45, 0x067B: 40, 0x2E8A: 35}


class ExitCode(IntEnum):
    OK = 0
    USAGE = 2
    ESPTOOL_MISSING = 10
    NO_PORT = 11
    NO_ESP32C3 = 12
    PORT_BUSY = 13
    HANDSHAKE_FAILED = 14
    SELECTION_INVALID = 20
    CONFIRM_REQUIRED = 21
    DOWNLOAD_FAILED = 22
    INTEGRITY_FAILED = 23
    WRITE_FAILED = 30
    VERIFY_FAILED = 31
    INTERRUPTED = 130


class DownloadError(RuntimeError):
    """固件索引或固件下载失败。"""


class IntegrityError(RuntimeError):
    """固件大小或 SHA256 校验失败。"""


class FlashError(RuntimeError):
    """带退出码、阶段和排查建议的可控失败。"""

    def __init__(self, code: ExitCode, stage: str, message: str, hints: Optional[Sequence[str]] = None):
        super().__init__(message)
        self.code = ExitCode(code)
        self.stage = stage
        self.hints = list(hints or [])


@dataclass
class PortInfo:
    device: str
    description: str = ""
    hwid: str = ""
    vid: Optional[int] = None
    pid: Optional[int] = None
    score: int = 0

    def to_dict(self) -> Dict[str, object]:
        return {
            "device": self.device,
            "description": self.description,
            "hwid": self.hwid,
            "vid": self.vid,
            "pid": self.pid,
            "score": self.score,
        }


@dataclass
class FirmwareSelection:
    tag: str
    version: str
    board: str
    label: str
    download_url: str
    sha256: str
    size: Optional[int]
    latest: bool
    filename: str
    local_path: Optional[Path] = None


@dataclass
class RunResult:
    argv: List[str]
    returncode: int
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False

    @property
    def output(self) -> str:
        parts = [part for part in (self.stdout, self.stderr) if part]
        return "\n".join(parts)


@dataclass
class ProbeResult:
    port: PortInfo
    ok: bool = False
    chip: str = ""
    baud: int = 0
    before: str = ""
    failure: str = ""
    message: str = ""


class Reporter:
    def __init__(self, json_mode: bool = False):
        self.json_mode = json_mode
        self.stream = sys.stderr if json_mode else sys.stdout
        self.warnings: List[str] = []

    def info(self, message: str) -> None:
        print(message, file=self.stream, flush=True)

    def warn(self, message: str) -> None:
        self.warnings.append(message)
        print(f"[warn] {message}", file=self.stream, flush=True)

    def error(self, message: str) -> None:
        print(f"[error] {message}", file=self.stream, flush=True)


def _as_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def run_command(argv: Sequence[str], timeout: int = 60) -> RunResult:
    """执行子进程；所有 esptool 调用都经过这里，便于测试替身。"""
    argv_list = [str(part) for part in argv]
    try:
        completed = subprocess.run(
            argv_list,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        return RunResult(
            argv_list,
            124,
            _as_text(exc.stdout),
            (_as_text(exc.stderr) + "\n命令超时").strip(),
            True,
        )
    except OSError as exc:
        return RunResult(argv_list, 127, "", str(exc))
    return RunResult(argv_list, completed.returncode, completed.stdout or "", completed.stderr or "")


def detect_esptool() -> Optional[List[str]]:
    candidates: List[List[str]] = [[sys.executable, "-m", "esptool"]]
    for name in ("esptool.py", "esptool"):
        path = shutil.which(name)
        if path:
            candidates.append([path])
    for candidate in candidates:
        result = run_command(list(candidate) + ["version"], timeout=20)
        if result.returncode == 0:
            return candidate
    return None


def read_url(url: str, timeout: int = INDEX_TIMEOUT) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme == "file":
        path = Path(urllib.request.url2pathname(parsed.path))
        try:
            return path.read_bytes()
        except OSError as exc:
            raise DownloadError(f"无法读取 {path}: {exc}") from exc
    if parsed.scheme not in ("http", "https"):
        raise DownloadError(f"不支持的地址协议: {parsed.scheme or '(空)'}")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise DownloadError(f"HTTP {exc.code}: {url}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise DownloadError(f"下载失败: {url} ({exc})") from exc


def load_releases(base_url: str) -> Dict[str, object]:
    base = base_url if base_url.endswith("/") else base_url + "/"
    releases_url = urllib.parse.urljoin(base, "firmware/releases.json")
    try:
        data = json.loads(read_url(releases_url).decode("utf-8"))
        if not isinstance(data, dict):
            raise DownloadError("releases.json 顶层不是对象")
        entries = data.get("releases")
        if not isinstance(entries, list) or not entries:
            raise DownloadError("releases.json 没有可用版本")
        return {
            "base": base,
            "latest": str(data.get("latest") or ""),
            "releases": [entry for entry in entries if isinstance(entry, dict)],
        }
    except DownloadError as releases_error:
        latest_url = urllib.parse.urljoin(base, "firmware/latest.json")
        try:
            data = json.loads(read_url(latest_url).decode("utf-8"))
        except (DownloadError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise DownloadError(f"无法读取固件索引: {releases_error}; {exc}") from exc
        if not isinstance(data, dict) or not data.get("available") or not isinstance(data.get("boards"), dict):
            reason = data.get("reason") if isinstance(data, dict) else "格式错误"
            raise DownloadError(f"固件索引不可用: {reason}")
        tag = str(data.get("tag") or ("v" + str(data.get("version") or "")))
        entry = {
            "tag": tag,
            "version": str(data.get("version") or ""),
            "latest": True,
            "boards": data.get("boards") or {},
        }
        return {"base": base, "latest": tag, "releases": [entry]}
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DownloadError(f"固件索引格式无效: {exc}") from exc


def resolve_selection(index: Dict[str, object], version: str, board: str, confirm_rollback: bool) -> FirmwareSelection:
    entries = [entry for entry in index.get("releases", []) if isinstance(entry, dict)]
    if not entries:
        raise FlashError(ExitCode.SELECTION_INVALID, "select", "固件索引没有可用版本")
    latest_tag = str(index.get("latest") or "")
    if not latest_tag:
        latest_tag = next((str(entry.get("tag") or "") for entry in entries if entry.get("latest")), "")
    if not latest_tag:
        latest_tag = str(entries[0].get("tag") or "")

    requested = (version or "latest").strip()
    chosen: Optional[Dict[str, object]] = None
    if requested.lower() == "latest":
        chosen = next((entry for entry in entries if str(entry.get("tag") or "") == latest_tag), None)
        if chosen is None:
            chosen = next((entry for entry in entries if entry.get("latest")), entries[0])
    else:
        wanted = requested.lstrip("vV")
        for entry in entries:
            tag = str(entry.get("tag") or "")
            ver = str(entry.get("version") or "")
            if tag == requested or tag.lstrip("vV") == wanted or ver == wanted:
                chosen = entry
                break
        if chosen is None:
            available = ", ".join(str(entry.get("tag") or "?") for entry in entries)
            raise FlashError(
                ExitCode.SELECTION_INVALID,
                "select",
                f"找不到版本 {requested}；可用版本: {available}",
            )

    tag = str(chosen.get("tag") or "")
    is_latest = bool(chosen.get("latest")) or (bool(tag) and tag == latest_tag)
    if not is_latest and not confirm_rollback:
        raise FlashError(
            ExitCode.CONFIRM_REQUIRED,
            "select",
            f"{tag} 不是最新版本，回滚会覆盖设备当前固件与 NVS；请先向用户确认，再加 --confirm-rollback 重试",
            hints=[f"最新版本: {latest_tag}"],
        )

    boards = chosen.get("boards") if isinstance(chosen.get("boards"), dict) else {}
    item = boards.get(board)
    if not isinstance(item, dict):
        available = ", ".join(sorted(str(name) for name in boards)) or "(无)"
        raise FlashError(
            ExitCode.SELECTION_INVALID,
            "select",
            f"{tag} 没有板型 {board} 的固件；可用板型: {available}",
        )
    sha = str(item.get("sha256") or "").strip().lower()
    if not SHA256_RE.fullmatch(sha):
        raise FlashError(ExitCode.INTEGRITY_FAILED, "select", f"{tag} 的固件索引缺少有效 SHA256，拒绝刷写")
    download = str(item.get("download") or "").strip()
    if not download:
        raise FlashError(ExitCode.SELECTION_INVALID, "select", f"{tag} 的 {board} 缺少固件下载地址")
    url = urllib.parse.urljoin(str(index.get("base") or DEFAULT_BASE_URL), download)
    filename = Path(urllib.parse.urlparse(url).path).name or f"bikepower-c-{board}-{tag}.bin"
    if not FIRMWARE_NAME_RE.fullmatch(filename):
        filename = f"bikepower-c-{board}-{tag}.bin"
    raw_size = item.get("size")
    size = int(raw_size) if isinstance(raw_size, (int, float)) and not isinstance(raw_size, bool) else None
    return FirmwareSelection(
        tag=tag,
        version=str(chosen.get("version") or tag.lstrip("vV")),
        board=board,
        label=str(item.get("label") or board),
        download_url=url,
        sha256=sha,
        size=size,
        latest=is_latest,
        filename=filename,
    )


def local_selection(path_value: str, sha_value: Optional[str]) -> FirmwareSelection:
    path = Path(path_value).expanduser()
    if not path.is_file():
        raise FlashError(ExitCode.SELECTION_INVALID, "select", f"本地固件不存在: {path}")
    expected = (sha_value or "").strip().lower()
    if not expected:
        sidecar = path.with_name(path.name + ".sha256")
        if sidecar.is_file():
            try:
                for line in sidecar.read_text(encoding="utf-8").splitlines():
                    parts = line.strip().split()
                    if parts and SHA256_RE.fullmatch(parts[0]):
                        if len(parts) == 1 or parts[1].lstrip("*") == path.name:
                            expected = parts[0].lower()
                            break
            except OSError as exc:
                raise FlashError(ExitCode.SELECTION_INVALID, "select", f"无法读取 {sidecar}: {exc}") from exc
    if not SHA256_RE.fullmatch(expected):
        raise FlashError(
            ExitCode.SELECTION_INVALID,
            "select",
            "本地固件必须提供 --sha256 <64 位哈希> 或同名 .sha256 文件",
        )
    return FirmwareSelection(
        tag="local",
        version="local",
        board=DEFAULT_BOARD,
        label="本地固件",
        download_url=path.resolve().as_uri(),
        sha256=expected,
        size=None,
        latest=True,
        filename=path.name,
        local_path=path,
    )


def validate_firmware(size: int, digest: str, expected_sha256: str, expected_size: Optional[int]) -> None:
    if size <= 0:
        raise IntegrityError("固件文件为空")
    if size > MAX_FIRMWARE_BYTES:
        raise IntegrityError(f"固件大小 {size} 字节超过 4MB Flash 容量，拒绝写入")
    if expected_size is not None and int(expected_size) != size:
        raise IntegrityError(f"固件大小不一致：索引 {expected_size} 字节，实际 {size} 字节")
    if digest.lower() != expected_sha256.lower():
        raise IntegrityError(f"SHA256 不一致：期望 {expected_sha256.lower()}，实际 {digest}")


def prepare_firmware(selection: FirmwareSelection, temp_dir: Path, reporter: Reporter) -> Tuple[Path, str, int]:
    if selection.local_path is not None:
        path = selection.local_path
        try:
            data = path.read_bytes()
        except OSError as exc:
            raise FlashError(ExitCode.SELECTION_INVALID, "download", f"无法读取本地固件: {exc}") from exc
        digest = hashlib.sha256(data).hexdigest()
        size = len(data)
        try:
            validate_firmware(size, digest, selection.sha256, None)
        except IntegrityError as exc:
            raise FlashError(
                ExitCode.INTEGRITY_FAILED,
                "download",
                f"本地固件校验失败: {exc}",
                hints=["不要写入该文件；核对 --sha256 或重新获取固件"],
            ) from exc
        reporter.info(f"本地固件校验通过: {path.name}（{size} 字节）")
        return path, digest, size

    reporter.info(f"下载固件: {selection.download_url}")
    try:
        data = read_url(selection.download_url, timeout=DOWNLOAD_TIMEOUT)
    except DownloadError as exc:
        raise FlashError(
            ExitCode.DOWNLOAD_FAILED,
            "download",
            f"固件下载失败: {exc}",
            hints=["检查网络后重试", "也可以用 --firmware <本地 bin> --sha256 <哈希> 离线刷写"],
        ) from exc
    digest = hashlib.sha256(data).hexdigest()
    size = len(data)
    try:
        validate_firmware(size, digest, selection.sha256, selection.size)
    except IntegrityError as exc:
        raise FlashError(
            ExitCode.INTEGRITY_FAILED,
            "download",
            f"固件完整性校验失败: {exc}",
            hints=["不要写入该文件；重新运行脚本或检查固件索引"],
        ) from exc
    dest = temp_dir / selection.filename
    dest.write_bytes(data)
    reporter.info(f"固件校验通过: {size} 字节，SHA256 {digest}")
    return dest, digest, size


def _fallback_ports() -> List[PortInfo]:
    patterns: List[str] = []
    if sys.platform.startswith("linux"):
        patterns = ["/dev/ttyUSB*", "/dev/ttyACM*", "/dev/serial/by-id/*"]
    elif sys.platform == "darwin":
        patterns = ["/dev/cu.usb*", "/dev/cu.wchusbserial*", "/dev/cu.SLAB_USBtoUART*", "/dev/cu.usbserial*"]
    seen = set()
    ports: List[PortInfo] = []
    for pattern in patterns:
        for path in sorted(Path("/").glob(pattern.lstrip("/"))):
            device = str(path)
            if device in seen or any(hint in device.lower() for hint in VIRTUAL_PORT_HINTS):
                continue
            seen.add(device)
            ports.append(PortInfo(device=device, description="串口候选", score=20 if "/cu." in device else 10))
    ports.sort(key=lambda port: (-port.score, port.device))
    return ports


def enumerate_ports() -> List[PortInfo]:
    try:
        from serial.tools import list_ports  # type: ignore
    except Exception:
        return _fallback_ports()
    try:
        raw_ports = list(list_ports.comports())
    except Exception:
        return _fallback_ports()
    ports: List[PortInfo] = []
    for raw in raw_ports:
        device = str(getattr(raw, "device", "") or "")
        if not device:
            continue
        description = str(getattr(raw, "description", "") or "")
        hwid = str(getattr(raw, "hwid", "") or "")
        vid = getattr(raw, "vid", None)
        pid = getattr(raw, "pid", None)
        text = f"{device} {description} {hwid}".lower()
        if any(hint in text for hint in VIRTUAL_PORT_HINTS):
            continue
        score = 0
        if isinstance(vid, int) and vid in USB_VID_SCORES:
            score += USB_VID_SCORES[vid]
        if any(key in text for key in ("usb", "serial", "jtag", "uart", "cp210", "ch34", "ftdi", "wch")):
            score += 25
        if sys.platform == "darwin" and device.startswith("/dev/cu."):
            score += 10
        ports.append(
            PortInfo(
                device=device,
                description=description,
                hwid=hwid,
                vid=vid if isinstance(vid, int) else None,
                pid=pid if isinstance(pid, int) else None,
                score=score,
            )
        )
    if sys.platform == "darwin":
        devices = {port.device for port in ports}
        ports = [
            port for port in ports
            if not (port.device.startswith("/dev/tty.") and ("/dev/cu." + port.device[len("/dev/tty."):]) in devices)
        ]
    ports.sort(key=lambda port: (-port.score, port.device))
    return ports


def baud_sequence(preferred: int) -> Tuple[int, ...]:
    sequence: List[int] = []
    for value in (int(preferred), FALLBACK_BAUD):
        if value not in sequence:
            sequence.append(value)
    return tuple(sequence)


def summarize(text: str, limit: int = 220) -> str:
    clean = ANSI_RE.sub("", text or "")
    lines = [line.strip() for line in clean.splitlines() if line.strip()]
    if not lines:
        return "无输出"
    keywords = ("error", "fail", "fatal", "timeout", "timed out", "denied", "busy", "no such", "wrong")
    interesting = [line for line in lines if any(keyword in line.lower() for keyword in keywords)]
    line = interesting[-1] if interesting else lines[-1]
    return line if len(line) <= limit else line[: limit - 1] + "…"


def classify_failure(text: str) -> str:
    lower = (text or "").lower()
    if any(pattern in lower for pattern in GONE_PATTERNS):
        return "gone"
    if any(pattern in lower for pattern in BUSY_PATTERNS):
        return "busy"
    if any(pattern in lower for pattern in WRONG_CHIP_PATTERNS):
        return "wrong_chip"
    if any(pattern in lower for pattern in TOOL_PATTERNS):
        return "tool"
    if any(pattern in lower for pattern in HANDSHAKE_PATTERNS):
        return "handshake"
    return "unknown"


def _extract_chip_line(text: str) -> str:
    for line in ANSI_RE.sub("", text or "").splitlines():
        stripped = line.strip()
        if stripped.startswith("Chip is "):
            return stripped[len("Chip is "):].strip()
    return ""


def probe_port(port: PortInfo, esptool: Sequence[str], bauds: Sequence[int]) -> ProbeResult:
    last = ProbeResult(port=port, ok=False, failure="handshake", message="未探测")
    for baud in bauds:
        for before in ("no_reset", "default_reset"):
            argv = list(esptool) + [
                "--port", port.device,
                "--baud", str(baud),
                "--before", before,
                "--after", "no_reset",
                "--connect-attempts", "2",
                "chip_id",
            ]
            result = run_command(argv, timeout=PROBE_TIMEOUT)
            text = result.output
            if result.returncode == 0 and TARGET_CHIP_NAME in text:
                chip = _extract_chip_line(text) or TARGET_CHIP_NAME
                return ProbeResult(port=port, ok=True, chip=chip, baud=baud, before=before)
            if result.returncode == 0 and "Chip is " in text:
                chip = _extract_chip_line(text) or "未知芯片"
                return ProbeResult(port=port, ok=False, failure="wrong_chip", message=f"识别到 {chip}，不是 {TARGET_CHIP_NAME}")
            kind = classify_failure(text)
            if kind == "busy":
                return ProbeResult(port=port, ok=False, failure="busy", message=summarize(text))
            if kind == "gone":
                return ProbeResult(port=port, ok=False, failure="gone", message=summarize(text))
            if kind == "tool":
                raise FlashError(ExitCode.ESPTOOL_MISSING, "probe", f"esptool 调用失败: {summarize(text)}")
            last = ProbeResult(port=port, ok=False, failure="handshake", message=summarize(text))
    return last


def describe_failure(result: ProbeResult) -> str:
    labels = {
        "busy": "串口被占用",
        "gone": "串口已不存在",
        "wrong_chip": "不是 ESP32-C3",
        "handshake": "无法握手",
    }
    label = labels.get(result.failure, result.failure or "未知错误")
    return f"{label}（{result.message}）" if result.message else label


def port_failure_error(failures: Sequence[ProbeResult]) -> FlashError:
    kinds = [failure.failure for failure in failures]
    detail = "；".join(f"{failure.port.device}: {describe_failure(failure)}" for failure in failures)
    if any(kind == "handshake" for kind in kinds):
        return FlashError(
            ExitCode.HANDSHAKE_FAILED,
            "probe",
            f"无法与 ESP32-C3 握手：{detail}",
            hints=[
                "按住 BOOT 按钮不放，短按一下 RST，松开 RST 后再松开 BOOT，然后重试",
                "确认板子供电正常、数据线能传数据",
                "换一个 USB 口或数据线重试",
            ],
        )
    if any(kind == "busy" for kind in kinds):
        return FlashError(
            ExitCode.PORT_BUSY,
            "probe",
            f"串口被占用：{detail}",
            hints=[
                "关闭串口助手、Arduino IDE、其他刷写工具或其他占用串口的程序后重试",
                "确认没有其他 Agent 或脚本正在使用该串口",
            ],
        )
    if any(kind == "wrong_chip" for kind in kinds):
        return FlashError(
            ExitCode.NO_ESP32C3,
            "probe",
            f"没有找到 ESP32-C3：{detail}",
            hints=["确认连接的是 BikePower C（ESP32-C3）开发板", "接了多个串口设备时可用 --port 指定端口"],
        )
    return FlashError(
        ExitCode.NO_PORT,
        "probe",
        f"串口不可用：{detail}",
        hints=["重新插拔开发板，确认端口仍然存在", "换一个 USB 口或数据线重试"],
    )


def find_device(ports: Sequence[PortInfo], esptool: Sequence[str], bauds: Sequence[int], reporter: Reporter) -> ProbeResult:
    if not ports:
        raise FlashError(
            ExitCode.NO_PORT,
            "port",
            "没有发现可用串口",
            hints=[
                "确认使用能传数据的 USB 线，直插电脑 USB 口",
                "安装 CP210x / CH34x / FTDI 等 USB 串口驱动",
                "macOS 使用 /dev/cu.* 端口；Windows 在设备管理器确认 COM 口",
            ],
        )
    reporter.info("扫描串口: " + ", ".join(port.device for port in ports))
    failures: List[ProbeResult] = []
    for port in ports:
        reporter.info(f"探测 {port.device} ...")
        result = probe_port(port, esptool, bauds)
        if result.ok:
            reporter.info(f"已识别 {result.chip}：{port.device}（{result.baud} baud，{result.before}）")
            return result
        failures.append(result)
        reporter.warn(f"{port.device} 跳过: {describe_failure(result)}")
    raise port_failure_error(failures)


def write_command(esptool: Sequence[str], port: PortInfo, baud: int, before: str, firmware: Path) -> List[str]:
    return list(esptool) + [
        "--chip", TARGET_CHIP,
        "--port", port.device,
        "--baud", str(baud),
        "--before", before,
        "--after", "no_reset",
        "--connect-attempts", "3",
        "write_flash",
        *FLASH_ARGS,
        FLASH_OFFSET,
        str(firmware),
    ]


def verify_command(esptool: Sequence[str], port: PortInfo, baud: int, before: str, firmware: Path) -> List[str]:
    return list(esptool) + [
        "--chip", TARGET_CHIP,
        "--port", port.device,
        "--baud", str(baud),
        "--before", before,
        "--after", "hard_reset",
        "--connect-attempts", "3",
        "verify_flash",
        *FLASH_ARGS,
        FLASH_OFFSET,
        str(firmware),
    ]


def flash_device(probe: ProbeResult, firmware_path: Path, esptool: Sequence[str], reporter: Reporter) -> Tuple[ProbeResult, List[str]]:
    attempts = 0
    last_message = ""
    while attempts < 2:
        attempts += 1
        command = write_command(esptool, probe.port, probe.baud, probe.before, firmware_path)
        reporter.info("写入固件（0x0 全量）...")
        result = run_command(command, timeout=WRITE_TIMEOUT)
        if result.returncode == 0:
            break
        last_message = summarize(result.output)
        reporter.warn(f"第 {attempts} 次写入失败: {last_message}")
        if attempts >= 2:
            raise FlashError(
                ExitCode.WRITE_FAILED,
                "write",
                f"固件写入失败: {last_message}",
                hints=["重新进入下载模式后重跑脚本（会从 0x0 全量重写）", "检查数据线、供电和串口占用"],
            )
        reporter.warn("重新握手并以 115200 baud 重试一次（从 0x0 全量重写）")
        retry = probe_port(probe.port, esptool, (FALLBACK_BAUD,))
        if not retry.ok:
            raise FlashError(
                ExitCode.HANDSHAKE_FAILED,
                "write",
                f"写入失败后无法重新握手: {describe_failure(retry)}",
                hints=["按住 BOOT 按钮不放，短按 RST，松开 RST 后再松开 BOOT，然后重跑脚本"],
            )
        probe = retry

    verify = verify_command(esptool, probe.port, probe.baud, probe.before, firmware_path)
    reporter.info("回读校验（verify_flash）...")
    result = run_command(verify, timeout=VERIFY_TIMEOUT)
    if result.returncode != 0 and classify_failure(result.output) == "handshake":
        reporter.warn("校验前握手失败，重新握手后重试校验一次")
        retry = probe_port(probe.port, esptool, (FALLBACK_BAUD,))
        if retry.ok:
            probe = retry
            verify = verify_command(esptool, probe.port, probe.baud, probe.before, firmware_path)
            result = run_command(verify, timeout=VERIFY_TIMEOUT)
    if result.returncode != 0:
        raise FlashError(
            ExitCode.VERIFY_FAILED,
            "verify",
            f"回读校验失败: {summarize(result.output)}",
            hints=["不要忽略校验结果；重新下载并核对 SHA256 后重跑脚本", "检查数据线与供电，避免写入中断"],
        )
    reporter.info("verify_flash 校验通过，设备已复位。")
    return probe, verify


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flash.py",
        description="BikePower C 固件自动刷写（esptool 优先，自动扫描串口并校验）",
    )
    parser.add_argument("--version", default="latest", help="固件版本（默认 latest，如 v4.5.3）")
    parser.add_argument("--board", default=DEFAULT_BOARD, help=f"板型（默认 {DEFAULT_BOARD}）")
    parser.add_argument("--port", help="指定串口（默认自动扫描）")
    parser.add_argument("--baud", type=int, default=DEFAULT_BAUD,
                        help=f"首选波特率（默认 {DEFAULT_BAUD}，失败自动降到 {FALLBACK_BAUD}）")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="固件站点根地址")
    parser.add_argument("--firmware", help="本地 merged bin 路径（离线刷写，需配合 --sha256 或同名 .sha256）")
    parser.add_argument("--sha256", help="本地固件的 SHA256")
    parser.add_argument("--confirm-rollback", action="store_true", help="确认回滚到非最新版本")
    parser.add_argument("--dry-run", action="store_true", help="只下载校验、列串口、打印计划，不打开串口不写设备")
    parser.add_argument("--list-ports", action="store_true", help="只列出串口")
    parser.add_argument("--json", action="store_true", help="stdout 输出单个 JSON 对象，进度日志写 stderr")
    return parser


def run(args: argparse.Namespace, reporter: Reporter, payload: Dict[str, object]) -> ExitCode:
    if args.list_ports:
        ports = enumerate_ports()
        esptool = detect_esptool()
        payload.update({"stage": "list-ports", "ports": [port.to_dict() for port in ports], "esptool": esptool})
        reporter.info(f"发现 {len(ports)} 个串口")
        for port in ports:
            reporter.info(f"  {port.device}  {port.description}")
        if not esptool:
            reporter.warn("未检测到 esptool：请运行 python3 -m pip install --user esptool")
        return ExitCode.OK

    if args.firmware:
        selection = local_selection(args.firmware, args.sha256)
    else:
        try:
            index = load_releases(args.base_url)
        except DownloadError as exc:
            raise FlashError(
                ExitCode.DOWNLOAD_FAILED,
                "index",
                f"无法读取固件索引: {exc}",
                hints=["检查网络或 --base-url", "也可以用 --firmware <本地 bin> --sha256 <哈希> 离线刷写"],
            ) from exc
        selection = resolve_selection(index, args.version, args.board, args.confirm_rollback)

    payload.update({
        "tag": selection.tag,
        "version": selection.version,
        "board": selection.board,
        "label": selection.label,
        "download_url": selection.download_url,
        "expected_sha256": selection.sha256,
        "expected_size": selection.size,
        "latest": selection.latest,
    })

    with tempfile.TemporaryDirectory(prefix="bikepower-flash-") as temporary:
        firmware_path, digest, size = prepare_firmware(selection, Path(temporary), reporter)
        payload.update({"firmware_file": selection.filename, "sha256": digest, "size": size})
        ports = [PortInfo(device=args.port, description="用户指定")] if args.port else enumerate_ports()
        payload["ports"] = [port.to_dict() for port in ports]
        esptool = detect_esptool()
        payload["esptool"] = esptool

        if args.dry_run:
            placeholder = ports[0].device if len(ports) == 1 else "<PORT>"
            plan_esptool = esptool or [sys.executable, "-m", "esptool"]
            plan_port = PortInfo(device=placeholder)
            write_cmd = write_command(plan_esptool, plan_port, args.baud, "<MODE>", firmware_path)
            verify_cmd = verify_command(plan_esptool, plan_port, args.baud, "<MODE>", firmware_path)
            payload.update({
                "stage": "dry-run",
                "planned_commands": {"write": write_cmd, "verify": verify_cmd},
            })
            reporter.info("[dry-run] 未打开串口、未写入设备")
            reporter.info(f"固件: {selection.filename}（{size} 字节，SHA256 {digest}）")
            reporter.info("串口候选: " + (", ".join(port.device for port in ports) if ports else "(未发现)"))
            reporter.info("写入命令: " + " ".join(write_cmd))
            reporter.info("校验命令: " + " ".join(verify_cmd))
            if not esptool:
                reporter.warn("未检测到 esptool：正式刷写前请运行 python3 -m pip install --user esptool")
            return ExitCode.OK

        if not esptool:
            raise FlashError(
                ExitCode.ESPTOOL_MISSING,
                "preflight",
                "未检测到 esptool",
                hints=[
                    "运行 python3 -m pip install --user esptool 后重试",
                    "确认 python3 -m esptool version 能正常输出版本",
                ],
            )
        probe = find_device(ports, esptool, baud_sequence(args.baud), reporter)
        payload.update({"port": probe.port.device, "baud": probe.baud, "before": probe.before, "chip": probe.chip})
        probe, verify_cmd = flash_device(probe, firmware_path, esptool, reporter)
        payload.update({
            "stage": "done",
            "port": probe.port.device,
            "baud": probe.baud,
            "before": probe.before,
            "commands": {
                "write": write_command(esptool, probe.port, probe.baud, probe.before, firmware_path),
                "verify": verify_cmd,
            },
            "verified": True,
        })
        reporter.info(
            f"刷写完成：{selection.tag} / {selection.label} / {probe.port.device} / 0x0 / verify_flash 通过"
        )
        return ExitCode.OK


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    reporter = Reporter(json_mode=args.json)
    payload: Dict[str, object] = {"schema_version": 1, "ok": False, "code": 0, "stage": "init"}
    try:
        code = int(run(args, reporter, payload))
    except FlashError as exc:
        reporter.error(str(exc))
        for hint in exc.hints:
            reporter.info(f"  - {hint}")
        payload.update({
            "ok": False,
            "code": int(exc.code),
            "stage": exc.stage,
            "message": str(exc),
            "hints": list(exc.hints),
        })
        code = int(exc.code)
    except KeyboardInterrupt:
        message = "已中断；如写入被中断，请重新进入下载模式后重跑脚本（从 0x0 全量重写）"
        reporter.error(message)
        payload.update({
            "ok": False,
            "code": int(ExitCode.INTERRUPTED),
            "stage": "interrupted",
            "message": message,
        })
        code = int(ExitCode.INTERRUPTED)
    payload["ok"] = code == 0
    payload["code"] = code
    payload["warnings"] = list(reporter.warnings)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
