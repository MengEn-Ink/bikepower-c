#!/usr/bin/env python3
"""bikepower-flash Skill 与 esptool 自动刷写脚本回归（不访问真实串口）。"""

import contextlib
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / ".trae" / "skills" / "bikepower-flash"
SKILL_PATH = SKILL_DIR / "SKILL.md"
SCRIPT_PATH = SKILL_DIR / "scripts" / "flash.py"

SPEC = importlib.util.spec_from_file_location("bikepower_flash_skill", SCRIPT_PATH)
flash = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = flash
SPEC.loader.exec_module(flash)


def arg_value(argv, flag):
    if flag not in argv:
        return None
    return argv[argv.index(flag) + 1]


class FakeEsptool:
    """按参数返回可控的 esptool 结果，并记录全部调用。"""

    def __init__(self):
        self.calls = []
        self.port_states = {}
        self.default_state = "c3"
        self.chip_failures = set()
        self.write_outcomes = []
        self.verify_outcomes = []

    def __call__(self, argv, timeout=60):
        argv = [str(part) for part in argv]
        self.calls.append(argv)
        command = next((name for name in ("chip_id", "write_flash", "verify_flash", "version") if name in argv), "")
        if command == "version":
            return flash.RunResult(argv, 0, "esptool.py v4.7.0\n", "")
        if command == "chip_id":
            device = arg_value(argv, "--port")
            baud = int(arg_value(argv, "--baud"))
            before = arg_value(argv, "--before")
            if (device, baud, before) in self.chip_failures:
                return flash.RunResult(
                    argv, 2, "",
                    "A fatal error occurred: Failed to connect to Espressif device: No serial data received.\n",
                )
            state = self.port_states.get(device, self.default_state)
            if state == "c3":
                return flash.RunResult(
                    argv, 0,
                    "Chip is ESP32-C3 (QFN32) (revision v0.4)\nChip ID: 0x00000000\n",
                    "",
                )
            if state == "other":
                return flash.RunResult(argv, 0, "Chip is ESP32-S3 (QFN32) (revision v0.2)\n", "")
            if state == "busy":
                return flash.RunResult(
                    argv, 2, "",
                    "A fatal error occurred: Could not open port /dev/x: [Errno 16] Resource busy: '/dev/x'\n",
                )
            if state == "gone":
                return flash.RunResult(
                    argv, 2, "",
                    "could not open port /dev/x: [Errno 2] No such file or directory: '/dev/x'\n",
                )
            return flash.RunResult(
                argv, 2, "",
                "A fatal error occurred: Failed to connect to Espressif device: No serial data received.\n",
            )
        if command == "write_flash":
            outcome = self.write_outcomes.pop(0) if self.write_outcomes else 0
            if outcome == 0:
                return flash.RunResult(argv, 0, "Wrote 4096 bytes... Hash of data verified.\n", "")
            return flash.RunResult(
                argv, 2, "",
                "A fatal error occurred: Serial data stream stopped: Possible serial noise or corruption.\n",
            )
        if command == "verify_flash":
            outcome = self.verify_outcomes.pop(0) if self.verify_outcomes else 0
            if outcome == 0:
                return flash.RunResult(argv, 0, "Verifying...\nHash verified.\n", "")
            if outcome == "handshake":
                return flash.RunResult(
                    argv, 2, "",
                    "A fatal error occurred: Failed to connect to Espressif device: No serial data received.\n",
                )
            return flash.RunResult(argv, 2, "", "A fatal error occurred: Verify failed.\n")
        return flash.RunResult(argv, 1, "", f"unexpected command: {argv}")

    def commands(self, name):
        return [call for call in self.calls if name in call]


class FlashSkillTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name) / "site"
        (self.base / "firmware").mkdir(parents=True)
        self.payload = b"BIKEPOWER-C-MERGED-BIN" * 256
        self.sha = hashlib.sha256(self.payload).hexdigest()
        self.latest_name = "bikepower-c-generic-c3-v4.5.3.bin"
        self.old_name = "bikepower-c-generic-c3-v4.5.2.bin"
        (self.base / "firmware" / self.latest_name).write_bytes(self.payload)
        (self.base / "firmware" / self.old_name).write_bytes(self.payload)
        self.write_releases()
        self.base_url = self.base.as_uri() + "/"

    def tearDown(self):
        self.temp.cleanup()

    def write_releases(self, latest_sha=None, old_sha=None, include_old=True):
        releases = [{
            "tag": "v4.5.3",
            "version": "4.5.3",
            "latest": True,
            "boards": {
                "generic-c3": {
                    "download": f"firmware/{self.latest_name}",
                    "sha256": latest_sha or self.sha,
                    "size": len(self.payload),
                    "label": "通用 ESP32-C3",
                }
            },
        }]
        if include_old:
            releases.append({
                "tag": "v4.5.2",
                "version": "4.5.2",
                "latest": False,
                "boards": {
                    "generic-c3": {
                        "download": f"firmware/{self.old_name}",
                        "sha256": old_sha or self.sha,
                        "size": len(self.payload),
                        "label": "通用 ESP32-C3",
                    }
                },
            })
        index = {"schema_version": 1, "latest": "v4.5.3", "releases": releases}
        (self.base / "firmware" / "releases.json").write_text(
            json.dumps(index, ensure_ascii=False), encoding="utf-8"
        )

    def run_flash(self, extra_args, fake=None, ports=None, esptool=("esptool",)):
        fake = fake or FakeEsptool()
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(flash, "enumerate_ports", return_value=list(ports or [])), \
             patch.object(flash, "detect_esptool", return_value=list(esptool) if esptool else None), \
             patch.object(flash, "run_command", side_effect=fake):
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = flash.main(["--base-url", self.base_url, "--json", *extra_args])
        try:
            payload = json.loads(stdout.getvalue())
        except json.JSONDecodeError:
            self.fail(f"stdout 不是 JSON: {stdout.getvalue()!r} stderr={stderr.getvalue()!r}")
        return code, payload, fake

    def test_skill_document_and_script_contract(self):
        text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertIn('name: "bikepower-flash"', text)
        for token in (
            "esptool", "verify_flash", "0x0", "SHA256", "BOOT", "RST",
            "自动扫描串口", "浏览器", "--dry-run", "--confirm-rollback",
            "skills/bikepower-flash/scripts/flash.py",
        ):
            self.assertIn(token, text, f"Skill 文档缺少 {token}")
        compile(SCRIPT_PATH.read_text(encoding="utf-8"), str(SCRIPT_PATH), "exec")

    def test_dry_run_verifies_firmware_and_plans_without_touching_device(self):
        ports = [flash.PortInfo("/dev/cu.usbmodem1101", "USB JTAG/serial debug unit")]
        code, payload, fake = self.run_flash(["--dry-run"], ports=ports)
        self.assertEqual(code, 0)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["stage"], "dry-run")
        self.assertEqual(payload["sha256"], self.sha)
        self.assertEqual(payload["size"], len(self.payload))
        self.assertEqual(payload["ports"][0]["device"], "/dev/cu.usbmodem1101")
        write_cmd = payload["planned_commands"]["write"]
        verify_cmd = payload["planned_commands"]["verify"]
        self.assertIn("write_flash", write_cmd)
        self.assertIn("verify_flash", verify_cmd)
        self.assertEqual(arg_value(write_cmd, "--chip"), "esp32c3")
        self.assertIn("0x0", write_cmd)
        self.assertIn("dio", write_cmd)
        self.assertIn("80m", write_cmd)
        self.assertIn("4MB", write_cmd)
        self.assertEqual(fake.calls, [])

    def test_auto_scans_ports_and_selects_esp32c3(self):
        fake = FakeEsptool()
        fake.port_states = {
            "/dev/cu.usbserial-0001": "other",
            "/dev/cu.usbmodem1101": "c3",
        }
        ports = [
            flash.PortInfo("/dev/cu.usbserial-0001", "USB Serial"),
            flash.PortInfo("/dev/cu.usbmodem1101", "USB JTAG/serial debug unit"),
        ]
        code, payload, fake = self.run_flash([], fake=fake, ports=ports)
        self.assertEqual(code, 0)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["verified"])
        self.assertEqual(payload["port"], "/dev/cu.usbmodem1101")
        probes = fake.commands("chip_id")
        self.assertEqual(arg_value(probes[0], "--port"), "/dev/cu.usbserial-0001")
        self.assertTrue(any(arg_value(call, "--port") == "/dev/cu.usbmodem1101" for call in probes))
        self.assertEqual(arg_value(probes[0], "--after"), "no_reset")
        writes = fake.commands("write_flash")
        self.assertEqual(len(writes), 1)
        self.assertEqual(arg_value(writes[0], "--port"), "/dev/cu.usbmodem1101")
        self.assertEqual(arg_value(writes[0], "--chip"), "esp32c3")
        self.assertEqual(arg_value(writes[0], "--baud"), "460800")
        self.assertEqual(arg_value(writes[0], "--after"), "no_reset")
        self.assertEqual(writes[0][-2], "0x0")
        verifies = fake.commands("verify_flash")
        self.assertEqual(len(verifies), 1)
        self.assertEqual(arg_value(verifies[0], "--after"), "hard_reset")
        self.assertEqual(verifies[0][-2], "0x0")

    def test_probe_falls_back_to_default_reset_and_keeps_mode(self):
        fake = FakeEsptool()
        fake.chip_failures = {("/dev/cu.usbmodem1101", 460800, "no_reset")}
        code, payload, fake = self.run_flash([], fake=fake, ports=[flash.PortInfo("/dev/cu.usbmodem1101")])
        self.assertEqual(code, 0)
        self.assertEqual(payload["before"], "default_reset")
        self.assertEqual(arg_value(fake.commands("write_flash")[0], "--before"), "default_reset")
        self.assertEqual(arg_value(fake.commands("verify_flash")[0], "--before"), "default_reset")

    def test_baud_falls_back_to_115200_when_460800_fails(self):
        fake = FakeEsptool()
        fake.chip_failures = {
            ("/dev/cu.usbmodem1101", 460800, "no_reset"),
            ("/dev/cu.usbmodem1101", 460800, "default_reset"),
        }
        code, payload, fake = self.run_flash([], fake=fake, ports=[flash.PortInfo("/dev/cu.usbmodem1101")])
        self.assertEqual(code, 0)
        self.assertEqual(payload["baud"], 115200)
        self.assertEqual(arg_value(fake.commands("write_flash")[0], "--baud"), "115200")
        self.assertEqual(len(fake.commands("chip_id")), 3)

    def test_port_busy_returns_actionable_exit_code(self):
        fake = FakeEsptool()
        fake.port_states = {"/dev/cu.usbmodem1101": "busy"}
        code, payload, fake = self.run_flash([], fake=fake, ports=[flash.PortInfo("/dev/cu.usbmodem1101")])
        self.assertEqual(code, int(flash.ExitCode.PORT_BUSY))
        self.assertFalse(payload["ok"])
        self.assertIn("占用", payload["message"])
        self.assertTrue(any("关闭串口" in hint for hint in payload["hints"]))
        self.assertEqual(fake.commands("write_flash"), [])

    def test_no_ports_returns_no_port(self):
        code, payload, fake = self.run_flash([], ports=[])
        self.assertEqual(code, int(flash.ExitCode.NO_PORT))
        self.assertIn("没有发现可用串口", payload["message"])
        self.assertEqual(fake.commands("write_flash"), [])

    def test_wrong_chip_only_returns_no_esp32c3(self):
        fake = FakeEsptool()
        fake.port_states = {"/dev/cu.usbserial-1": "other"}
        code, payload, fake = self.run_flash([], fake=fake, ports=[flash.PortInfo("/dev/cu.usbserial-1")])
        self.assertEqual(code, int(flash.ExitCode.NO_ESP32C3))
        self.assertIn("ESP32-S3", payload["message"])
        self.assertEqual(fake.commands("write_flash"), [])

    def test_sha256_mismatch_stops_before_any_serial_probe(self):
        self.write_releases(latest_sha="0" * 64)
        fake = FakeEsptool()
        code, payload, fake = self.run_flash([], fake=fake, ports=[flash.PortInfo("/dev/cu.usbmodem1101")])
        self.assertEqual(code, int(flash.ExitCode.INTEGRITY_FAILED))
        self.assertIn("SHA256", payload["message"])
        self.assertEqual(fake.calls, [])

    def test_write_failure_retries_once_at_115200_then_succeeds(self):
        fake = FakeEsptool()
        fake.write_outcomes = [2, 0]
        code, payload, fake = self.run_flash([], fake=fake, ports=[flash.PortInfo("/dev/cu.usbmodem1101")])
        self.assertEqual(code, 0)
        writes = fake.commands("write_flash")
        self.assertEqual(len(writes), 2)
        self.assertEqual(arg_value(writes[0], "--baud"), "460800")
        self.assertEqual(arg_value(writes[1], "--baud"), "115200")
        last_probe = fake.commands("chip_id")[-1]
        self.assertEqual(arg_value(last_probe, "--baud"), "115200")
        self.assertEqual(len(fake.commands("verify_flash")), 1)

    def test_write_failure_twice_returns_write_failed_without_verify(self):
        fake = FakeEsptool()
        fake.write_outcomes = [2, 2]
        code, payload, fake = self.run_flash([], fake=fake, ports=[flash.PortInfo("/dev/cu.usbmodem1101")])
        self.assertEqual(code, int(flash.ExitCode.WRITE_FAILED))
        self.assertEqual(len(fake.commands("write_flash")), 2)
        self.assertEqual(fake.commands("verify_flash"), [])

    def test_verify_failure_stops_without_rewriting(self):
        fake = FakeEsptool()
        fake.verify_outcomes = [2]
        code, payload, fake = self.run_flash([], fake=fake, ports=[flash.PortInfo("/dev/cu.usbmodem1101")])
        self.assertEqual(code, int(flash.ExitCode.VERIFY_FAILED))
        self.assertEqual(len(fake.commands("write_flash")), 1)
        self.assertEqual(len(fake.commands("verify_flash")), 1)

    def test_verify_handshake_failure_reconnects_and_retries_verify(self):
        fake = FakeEsptool()
        fake.verify_outcomes = ["handshake", 0]
        code, payload, fake = self.run_flash([], fake=fake, ports=[flash.PortInfo("/dev/cu.usbmodem1101")])
        self.assertEqual(code, 0)
        self.assertEqual(len(fake.commands("verify_flash")), 2)
        self.assertEqual(len(fake.commands("write_flash")), 1)

    def test_rollback_requires_confirmation_and_flag_allows_dry_run(self):
        code, payload, _ = self.run_flash(["--version", "v4.5.2", "--dry-run"], ports=[])
        self.assertEqual(code, int(flash.ExitCode.CONFIRM_REQUIRED))
        self.assertIn("v4.5.2", payload["message"])
        code, payload, _ = self.run_flash(
            ["--version", "v4.5.2", "--confirm-rollback", "--dry-run"], ports=[]
        )
        self.assertEqual(code, 0)
        self.assertEqual(payload["tag"], "v4.5.2")

    def test_explicit_port_skips_port_scan(self):
        fake = FakeEsptool()
        stdout = io.StringIO()
        with patch.object(flash, "enumerate_ports", side_effect=AssertionError("不应枚举串口")), \
             patch.object(flash, "detect_esptool", return_value=["esptool"]), \
             patch.object(flash, "run_command", side_effect=fake):
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = flash.main(["--base-url", self.base_url, "--port", "/dev/custom", "--json"])
        payload = json.loads(stdout.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(payload["port"], "/dev/custom")
        self.assertEqual(arg_value(fake.commands("chip_id")[0], "--port"), "/dev/custom")

    def test_local_firmware_requires_sha256_and_accepts_sidecar(self):
        local = self.base / "local.bin"
        local.write_bytes(self.payload)
        code, payload, _ = self.run_flash(["--firmware", str(local), "--dry-run"], ports=[])
        self.assertEqual(code, int(flash.ExitCode.SELECTION_INVALID))
        code, payload, _ = self.run_flash(
            ["--firmware", str(local), "--sha256", self.sha, "--dry-run"], ports=[]
        )
        self.assertEqual(code, 0)
        self.assertEqual(payload["sha256"], self.sha)
        local.with_name(local.name + ".sha256").write_text(
            f"{self.sha}  {local.name}\n", encoding="utf-8"
        )
        code, payload, _ = self.run_flash(["--firmware", str(local), "--dry-run"], ports=[])
        self.assertEqual(code, 0)

    def test_missing_esptool_returns_install_hint(self):
        code, payload, _ = self.run_flash([], esptool=None, ports=[flash.PortInfo("/dev/x")])
        self.assertEqual(code, int(flash.ExitCode.ESPTOOL_MISSING))
        text = payload["message"] + " " + " ".join(payload["hints"])
        self.assertIn("pip install", text)

    def test_list_ports_outputs_json_without_esptool(self):
        ports = [flash.PortInfo("/dev/cu.usbmodem1101", "USB JTAG/serial debug unit", vid=0x303A, score=85)]
        code, payload, fake = self.run_flash(["--list-ports"], ports=ports, esptool=None)
        self.assertEqual(code, 0)
        self.assertEqual(payload["stage"], "list-ports")
        self.assertEqual(payload["ports"][0]["device"], "/dev/cu.usbmodem1101")
        self.assertEqual(fake.calls, [])

    def test_latest_json_fallback_when_releases_index_missing(self):
        (self.base / "firmware" / "releases.json").unlink()
        latest = {
            "schema_version": 1,
            "available": True,
            "tag": "v4.5.3",
            "version": "4.5.3",
            "boards": {
                "generic-c3": {
                    "download": f"firmware/{self.latest_name}",
                    "sha256": self.sha,
                    "size": len(self.payload),
                    "label": "通用 ESP32-C3",
                }
            },
        }
        (self.base / "firmware" / "latest.json").write_text(json.dumps(latest), encoding="utf-8")
        code, payload, _ = self.run_flash(["--dry-run"], ports=[])
        self.assertEqual(code, 0)
        self.assertEqual(payload["tag"], "v4.5.3")

    def test_missing_board_returns_selection_error(self):
        code, payload, _ = self.run_flash(["--board", "m5stamp-c3", "--dry-run"], ports=[])
        self.assertEqual(code, int(flash.ExitCode.SELECTION_INVALID))
        self.assertIn("m5stamp-c3", payload["message"])

    def test_failure_classification(self):
        self.assertEqual(
            flash.classify_failure("could not open port /dev/x: [Errno 2] No such file or directory"),
            "gone",
        )
        self.assertEqual(
            flash.classify_failure("could not open port COM3: PermissionError(13, 'Access is denied.')"),
            "busy",
        )
        self.assertEqual(
            flash.classify_failure("A fatal error occurred: Failed to connect to Espressif device: No serial data received."),
            "handshake",
        )
        self.assertEqual(
            flash.classify_failure("This chip is ESP32-S3 not ESP32-C3. Wrong --chip argument?"),
            "wrong_chip",
        )

    def test_baud_sequence(self):
        self.assertEqual(flash.baud_sequence(460800), (460800, 115200))
        self.assertEqual(flash.baud_sequence(115200), (115200,))


if __name__ == "__main__":
    unittest.main(verbosity=2)
