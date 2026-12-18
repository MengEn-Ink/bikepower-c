#!/usr/bin/env python3
"""BikePower C 操作门禁聚合入口。

把用户操作覆盖矩阵中的自动化脚本串成可重复执行的门禁，并输出 Markdown 报告。
quick：开发期快速检查；full：提交前无设备完整门禁；device：真机门禁。
"""
import argparse
import os
import shlex
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "tests" / "reports"
TOOLS_DIR = ROOT / "scripts" / "tools"
sys.path.insert(0, str(TOOLS_DIR))

from device_acceptance import (  # noqa: E402
    AcceptanceError,
    current_git_sha,
    load_record,
    new_record,
    read_firmware_version,
    set_item,
    validate_record,
    write_record,
)

IDF_CANDIDATES = [
    os.environ.get("IDF_PATH"),
    str(Path.home() / "esp" / "esp-idf-v5.5.4"),
    str((ROOT / ".." / "esp32-power" / "esp-idf").resolve()),
    "/home/mengen1014/work/esp32-power/esp-idf",
]


class Gate:
    def __init__(self, level, report, evidence_path=None):
        self.level = level
        self.report = report
        self.evidence_path = evidence_path
        self.rows = []
        self.failures = []

    def record(self, name, command, rc, output, required=True, acceptance_item=None):
        status = "PASS" if rc == 0 else "FAIL" if required else "SKIP"
        detail = tail(output)
        self.rows.append((datetime.now().strftime("%H:%M:%S"), status, name, command, detail))
        print(f"[operation-gate] {status} {name}")
        if detail:
            print(f"[operation-gate]   {detail}")
        if self.evidence_path and acceptance_item:
            record_gate_result(
                self.evidence_path,
                acceptance_item,
                rc=rc,
                output=output,
                command=command,
                required=required,
            )
        if rc != 0 and required:
            self.failures.append(f"{name}: rc={rc}")

    def note_skip(self, name, reason):
        self.rows.append((datetime.now().strftime("%H:%M:%S"), "SKIP", name, "", reason))
        print(f"[operation-gate] SKIP {name}: {reason}")

    def write_report(self):
        self.report.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "# BikePower C 操作门禁报告",
            "",
            f"- 等级：{self.level}",
            f"- 时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"- 结果：{'失败' if self.failures else '通过'}",
            "",
            "## 明细",
            "",
            "| 时间 | 状态 | 项目 | 命令 | 摘要 |",
            "|------|------|------|------|------|",
        ]
        for ts, status, name, command, detail in self.rows:
            lines.append(
                f"| {ts} | {status} | {escape(name)} | {escape(command)} | {escape(detail)} |"
            )
        if self.failures:
            lines.extend(["", "## 失败项", ""])
            for failure in self.failures:
                lines.append(f"- {failure}")
        self.report.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"[operation-gate] report: {self.report}")


def escape(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def tail(text, lines=6):
    text = (text or "").strip()
    if not text:
        return ""
    return " / ".join(text.splitlines()[-lines:])


def prepare_evidence(path, firmware_version, git_sha, board, operator):
    path = Path(path)
    if path.exists():
        record = load_record(path)
        validate_record(
            record,
            expected_version=firmware_version,
            expected_git_sha=git_sha,
            expected_board=board or None,
        )
        if operator and record["operator"] != operator:
            record["operator"] = operator
            record["updated_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
            write_record(path, record)
        return path
    if not board:
        return None
    record = new_record(firmware_version, git_sha, board, operator)
    write_record(path, record)
    return path


def record_gate_result(path, item_id, rc, output, command, required=True):
    del required
    record = load_record(path)
    status = "PASS" if rc == 0 else "FAIL"
    detail = tail(output) or f"rc={rc}"
    evidence = f"{command}: {detail}"
    set_item(record, item_id, status, evidence)
    write_record(path, record)


def run_shell(command, timeout):
    return subprocess.run(
        ["bash", "-lc", command],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=timeout,
    )


def idf_prefix():
    for path in [p for p in IDF_CANDIDATES if p]:
        export_sh = Path(path) / "export.sh"
        if export_sh.exists():
            return f". {export_sh} >/dev/null 2>&1 && "
    return ""


def run_step(gate, name, command, timeout=120, required=True, acceptance_item=None):
    try:
        result = run_shell(command, timeout)
        gate.record(
            name,
            command,
            result.returncode,
            result.stdout,
            required=required,
            acceptance_item=acceptance_item,
        )
    except subprocess.TimeoutExpired as exc:
        gate.record(
            name,
            command,
            124,
            (exc.stdout or "") + "\nTIMEOUT",
            required=required,
            acceptance_item=acceptance_item,
        )


def quick_steps(gate):
    run_step(gate, "Host 领域层单测", "make -C test run", 120)
    run_step(gate, "严格受限 JSON 导入 ASan/UBSan", "python3 tests/test_json_import.py", 60)
    run_step(gate, "测试进程有界回收", "python3 tests/test_process_runtime.py", 30)
    run_step(gate, "依赖诊断缺失/超时回归", "python3 tests/test_test_doctor.py", 30)
    run_step(gate, "实际镜像 SDK 身份", "python3 tests/test_virtual_build_identity.py", 30)
    run_step(gate, "虚拟设备时钟观察窗与超时", "python3 tests/test_virtual_observation.py", 30)
    run_step(gate, "上游桥接会话与扫描 ASan/UBSan", "python3 tests/test_bridge_session.py", 60)
    run_step(gate, "桥接主备恢复静态契约", "python3 tests/check_bridge_failover_contract.py", 30)
    run_step(gate, "BLE停止失败回滚 ASan/UBSan", "python3 tests/test_ble_stop_recovery.py", 60)
    run_step(gate, "双客户端容量/订阅/响应隔离 ASan/UBSan", "python3 tests/test_ble_multi_client.py", 60)
    run_step(gate, "生产配置 GATT ASan/UBSan", "python3 tests/test_ble_config_service.py", 60)
    run_step(gate, "审查固定输入回归", "python3 tests/test_audit_regressions.py", 60)
    run_step(gate, "控制确认与CCCD回归", "python3 tests/test_control_delivery.py", 60)
    run_step(gate, "生产通知快照 ASan/UBSan", "python3 tests/test_ble_runtime.py", 60)
    run_step(gate, "Host连接恢复与订阅交接 ASan/UBSan", "python3 tests/test_ble_connection_recovery.py", 60)
    run_step(gate, "BLE 标准与广播事务 ASan/UBSan", "python3 tests/test_ble_standard_contract.py", 60)
    run_step(gate, "会话加密初始化与安全存储 ASan/UBSan", "python3 tests/test_ble_session_security.py", 60)
    run_step(gate, "GATT布局变化与绑定订阅失效 ASan/UBSan", "python3 tests/test_ble_bond_cache.py", 60)
    run_step(gate, "BLE 协议 golden vectors", "python3 tests/test_ble_protocol_vectors.py", 60)
    run_step(gate, "BLE 配置 E2E 离线协议回归", "python3 tests/test_ble_config_e2e.py", 30)
    run_step(gate, "BLE E2E传输与目标隔离回归", "python3 tests/test_ble_e2e_transport.py", 30)
    run_step(gate, "核心harness数值/恢复/独占负例", "python3 tests/test_core_harness.py", 30)
    run_step(gate, "核心真机编排取消/恢复/控制隔离", "python3 tests/test_core_device_e2e.py", 30)
    run_step(gate, "触屏输入聚焦及移动视口固定", "python3 tests/test_portal_mobile_layout.py", 180)
    run_step(gate, "BLE 重连 harness 单测", "python3 tests/test_ble_reconnect_harness.py", 30)
    run_step(gate, "BLE profile harness 单测", "python3 tests/test_device_profile_harness.py", 30)
    run_step(gate, "BLE running 分阶段 harness 单测", "python3 tests/test_ble_running_harness.py", 30)
    run_step(gate, "设备门禁板型命令契约", "python3 tests/test_device_gate_commands.py", 30)
    run_step(gate, "WiFi 完成事件契约", "python3 tests/check_wifi_done_contract.py", 30)
    run_step(gate, "FTMS 控制点契约", "python3 tests/check_ftms_control_contract.py", 30)
    run_step(gate, "Mock 保存回显", "python3 tests/test_portal_config_save.py", 60)
    run_step(gate, "操作覆盖矩阵", "python3 tests/check_operation_coverage.py", 30)
    run_step(gate, "BLE 监控客户端静态门禁", "python3 tests/check_ble_monitor.py", 30)
    run_step(gate, "网页刷写站点生成回归", "python3 tests/test_prepare_web_flash_site.py", 30)
    run_step(gate, "bikepower-flash Skill 自动刷写回归", "python3 tests/test_bikepower_flash_skill.py", 30)
    run_step(gate, "GitHub Actions 与仓库治理契约", "python3 tests/check_github_workflows.py", 30)
    run_step(gate, "BLE 广播项监控静态门禁", "python3 tests/check_ble_broadcast_monitor.py", 30)
    run_step(gate, "门户结构", "python3 tests/check_portal_structure.py", 60)
    run_step(gate, "门户 JS", "python3 tests/check_portal_js.py", 60)
    run_step(gate, "压缩门户手机与桌面交互", "python3 tests/check_portal_render.py", 180)
    run_step(gate, "门户 HTTP 异常与恢复 E2E", "python3 tests/portal_exception_browser.py", 180)
    run_step(gate, "门户隐藏错误定位与草稿恢复", "node tests/test_portal_recovery_browser.cjs", 180)
    run_step(gate, "Pages BLE 事务异常与重试 E2E", "python3 tests/test_pages_exceptions.py", 120)
    run_step(gate, "设备遥测协议与生命周期", "python3 tests/test_device_telemetry.py", 60)


def full_steps(gate, build):
    quick_steps(gate)
    run_step(gate, "生产门户容量与超时 ASan/UBSan", "python3 tests/test_portal_runtime.py", 60)
    run_step(gate, "生产门户 HTTP 事务故障 ASan/UBSan", "python3 tests/test_portal_faults.py", 60)
    run_step(gate, "配置一致性", "python3 tests/check_config_consistency.py", 60)
    run_step(gate, "NVS schema", "python3 tests/check_nvs_schema.py", 60)
    run_step(gate, "板型描述表", "python3 tests/check_board_desc.py", 60)
    run_step(gate, "任务/WDT", "python3 tests/check_tasks_wdt.py", 60)
    run_step(gate, "维护工具功能回归", "python3 tests/test_maintenance_tools.py", 60)
    run_step(gate, "源码事实摘要", "python3 scripts/tools/doc_facts.py --check", 30)
    run_step(gate, "Markdown 链接及锚点", "python3 scripts/tools/check_markdown_links.py", 30)
    run_step(gate, "Release 产物门禁接线", "python3 tests/check_release_gate.py", 30)
    run_step(gate, "Release 产物门禁功能样例", "python3 tests/test_release_artifacts.py", 30)
    run_step(gate, "核心流程耐久", "python3 tests/test_core_flow_endurance.py", 240)
    if build:
        run_step(
            gate,
            "ESP-IDF 编译",
            f"{idf_prefix()}idf.py -D SDKCONFIG_DEFAULTS=sdkconfig.defaults reconfigure && idf.py build",
            300,
        )


def device_steps(gate, port, run_portal, device_profile, board):
    board_env = f"BIKEPOWER_EXPECT_BOARD={shlex.quote(board)} " if board else ""
    if port:
        run_step(
            gate,
            "串口启动日志",
            f"python3 tests/serial_capture.py -p {shlex.quote(port)} -d 12 --check-boot",
            30,
            acceptance_item="serial_boot",
        )
    else:
        gate.note_skip("串口启动日志", "未传 --port")
    if run_portal:
        run_step(
            gate,
            "BLE 骑行 profile 自测",
            board_env + "python3 tests/device_profile_harness.py --profile cycling",
            120,
            acceptance_item="ble_cycling",
        )
        run_step(
            gate,
            "BLE 跑步 profile 会话自测",
            board_env + "python3 tests/device_profile_harness.py --profile running",
            150,
            acceptance_item="ble_running",
        )
    elif device_profile == "cycling":
        run_step(
            gate,
            "BLE 骑行 profile 自测",
            board_env + "python3 tests/ble_selftest.py --profile cycling 12 250",
            90,
            acceptance_item="ble_cycling",
        )
        board_arg = f" --board {shlex.quote(board)}" if board else ""
        run_step(
            gate,
            "BLE 跑步 profile 会话自测",
            f"python3 tests/device_profile_ble_harness.py --profile running{board_arg}",
            180,
            acceptance_item="ble_running",
        )
    elif device_profile == "running":
        run_step(
            gate,
            "BLE 骑行 profile 自测",
            f"python3 tests/device_profile_ble_harness.py --profile cycling"
            + (f" --board {shlex.quote(board)}" if board else ""),
            150,
            acceptance_item="ble_cycling",
        )
        run_step(
            gate,
            "BLE 跑步 profile 会话自测",
            board_env + "python3 tests/ble_selftest.py --profile running --control 12",
            120,
            acceptance_item="ble_running",
        )
    else:
        gate.record(
            "BLE profile 选择",
            "--run-portal 或 --device-profile cycling|running",
            2,
            "单固件只暴露一个 GATT profile；未提供可验证的 profile 选择",
            required=True,
        )
    if port:
        board_arg = f" --board {shlex.quote(board)}" if board else ""
        run_step(
            gate,
            "BLE 全量配置读写与 NVS 持久化",
            f"python3 tests/ble_config_e2e.py --port {shlex.quote(port)}{board_arg}",
            240,
            acceptance_item="ble_config_rw",
        )
    else:
        gate.note_skip("BLE 全量配置读写与 NVS 持久化", "未传 --port，无法执行重启持久化验证")
    if run_portal:
        run_step(
            gate,
            "BLE 广播项数据面监控",
            "python3 tests/ble_broadcast_monitor.py",
            120,
            acceptance_item="broadcast_mask",
        )
    else:
        gate.note_skip("BLE 广播项数据面监控", "未传 --run-portal；需要设备处于配网态以便 /api/config 切换 broadcast_mask")
    reconnect_command = "python3 tests/stage3_conn_test.py"
    if port:
        reconnect_command += f" --port {shlex.quote(port)}"
    run_step(
        gate,
        "BLE 双次重连",
        reconnect_command,
        90,
        acceptance_item="ble_reconnect",
    )
    run_step(
        gate,
        "5 分钟设备耐久",
        "python3 tests/device_soak_5min.py --duration 300 --interval 15",
        400,
        acceptance_item="soak_5min",
    )
    gate.note_skip("BLE 浏览器监控", "运行 python3 scripts/tools/serve_ble_monitor.py 后用 Chrome/Edge 打开 ble-monitor.html；Web Bluetooth 首次授权必须人工点击")
    if run_portal:
        run_step(
            gate,
            "配网门户 HTTP 自测",
            "python3 tests/stage5_portal_test.py",
            180,
            acceptance_item="portal_http",
        )
    else:
        gate.note_skip("配网门户 HTTP 自测", "未传 --run-portal；需要设备处于配网态")
    gate.note_skip("人工按钮/LED/Zwift/MyWhoosh", "必须按 docs/dev/05-operation-test-gate.md 人工记录，不能冒充自动通过")


def main():
    parser = argparse.ArgumentParser(description="BikePower C 操作门禁聚合入口")
    parser.add_argument("--level", choices=("quick", "full", "device"), default="quick")
    parser.add_argument("--port", default="", help="真机串口，例如 /dev/cu.usbmodem101")
    parser.add_argument("--run-portal", action="store_true", help="device 模式下运行配网门户 HTTP 自测")
    parser.add_argument(
        "--device-profile",
        choices=("cycling", "running"),
        default="",
        help="未启用 --run-portal 时声明设备当前 GATT profile；另一 profile 保持 NOT_RUN",
    )
    parser.add_argument("--build", action="store_true", help="full 模式追加 idf.py build")
    parser.add_argument("--report", default="", help="报告输出路径")
    parser.add_argument("--board", choices=("generic-c3", "m5stamp-c3"), default="",
                        help="device 模式下新建证据时使用的板型")
    parser.add_argument("--operator", default="", help="device 模式下记录验收执行人")
    parser.add_argument("--evidence", default="",
                        help="device 模式下验收证据 JSON 路径；默认按板型写入 tests/reports/")
    args = parser.parse_args()

    report = Path(args.report) if args.report else REPORT_DIR / f"operation_gate_{args.level}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    evidence_path = None
    if args.level == "device":
        evidence_arg = args.evidence
        if not evidence_arg and args.board:
            evidence_arg = str(
                REPORT_DIR / f"device-acceptance-{args.board}.json"
            )
        elif not evidence_arg:
            evidence_arg = ""
        try:
            if evidence_arg:
                evidence_path = prepare_evidence(
                    evidence_arg,
                    firmware_version=read_firmware_version(),
                    git_sha=current_git_sha(),
                    board=args.board,
                    operator=args.operator,
                )
        except AcceptanceError as exc:
            print(f"[operation-gate] FAIL 无法准备验收证据: {exc}")
            return 1
        if evidence_path:
            print(f"[operation-gate] evidence: {evidence_path}")
        else:
            print("[operation-gate] evidence disabled: 文件不存在且未传 --board")
    gate = Gate(args.level, report, evidence_path=evidence_path)

    if args.level == "quick":
        quick_steps(gate)
    elif args.level == "full":
        full_steps(gate, args.build)
    else:
        device_steps(gate, args.port, args.run_portal, args.device_profile, args.board)

    gate.write_report()
    if gate.failures:
        print(f"[operation-gate] FAIL: {len(gate.failures)} failures")
        return 1
    print("[operation-gate] PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
