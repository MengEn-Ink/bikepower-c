#!/usr/bin/env python3
"""
TC-3c 常量一致性静态检查（无需设备）

校验 main/bikepower_config.h / domain_config.h / README.md / docs/ 之间的
常量值一致，防止文档与代码漂移。

用法:
    python3 tests/check_config_consistency.py
退出码: 0 全绿, 1 有失败
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_H = ROOT / "main" / "bikepower_config.h"
RADIO_CTRL = ROOT / "main" / "radio_ctrl.c"
DOMAIN_H = ROOT / "components" / "bikepower_domain" / "include" / "domain_config.h"
CONFIG_STORE_C = ROOT / "components" / "bikepower_domain" / "config_store.c"
APP_JS = ROOT / "main" / "web" / "app.js"
APP_MAIN_C = ROOT / "main" / "app_main.c"
MOCK_SERVER = ROOT / "tests" / "mock_server.py"
FIT_ANALYZER = ROOT / "tests" / "analyze_fit_reference.py"
FIT_REFERENCE = ROOT / "tests" / "fixtures" / "ride_reference_metrics.json"
REQUIREMENTS_TEST = ROOT / "requirements-test.txt"
AGENTS = ROOT / "AGENTS.md"
README = ROOT / "README.md"
PROGRESS = ROOT / "PROGRESS.md"
CHANGELOG = ROOT / "CHANGELOG.md"
DOC_INDEX = ROOT / "docs" / "INDEX.md"
DOCS_SUPERPOWERS = ROOT / "docs" / "superpowers"
DOCS_ROOT = ROOT / "docs"
PROJECT_CONTEXT = ROOT / ".trae" / "memory" / "project-context.md"
WIFI_RULES = ROOT / ".trae" / "rules" / "domain" / "wifi.md"
WIKI_HOME = ROOT / "docs" / "wiki" / "00-home.md"
PROTOCOL_DESIGN = ROOT / "docs" / "archive" / "14-top5-protocol-stability-design.md"
REVIEW_AND_OPTIMIZATION = ROOT / "docs" / "archive" / "19-project-review-and-optimization.md"
TECH_REF = ROOT / "docs" / "dev" / "01-technical-reference.md"
QUICKSTART = ROOT / "docs" / "user" / "01-quickstart.md"
USER_MANUAL = ROOT / "docs" / "user" / "02-user-manual.md"
NIMBLE_REWRITE = ROOT / "docs" / "archive" / "01-cidf-nimble-rewrite.md"
MPY_COMPARISON = ROOT / "docs" / "archive" / "02-micropython-vs-c-comparison.md"
REVIEW_CHECKLIST = ROOT / "docs" / "archive" / "03-review-checklist.md"
HW_CONSTRAINTS = ROOT / ".trae" / "rules" / "hardware-constraints.md"
BUILD_ALL = ROOT / "scripts" / "build_all.sh"
FLASH_LATEST = ROOT / "scripts" / "flash_latest.sh"
QUALITY_GATE = ROOT / "scripts" / "tools" / "quality_gate.py"
BLE_SELFTEST = ROOT / "tests" / "ble_selftest.py"
STAGE3_CONN_TEST = ROOT / "tests" / "stage3_conn_test.py"
BLE_BIKEPOWER_C = ROOT / "main" / "ble_bikepower.c"
WIFI_PORTAL_C = ROOT / "main" / "wifi_portal.c"
BLE_SCANNER_C = ROOT / "main" / "ble_scanner.c"
SDKCONFIG_DEFAULTS = ROOT / "sdkconfig.defaults"

TAG = "[TC-3c]"
g_pass = 0
g_fail = 0
failures = []


def check(cond: bool, msg: str):
    global g_pass, g_fail
    if cond:
        g_pass += 1
    else:
        g_fail += 1
        failures.append(msg)
        print(f"{TAG}   FAIL {msg}")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def extract_define(src: str, name: str):
    """从 C 头文件提取 #define NAME value，返回字符串值（去引号）或 None。"""
    m = re.search(rf'^#define\s+{re.escape(name)}\s+(.+)$', src, re.MULTILINE)
    if not m:
        return None
    line = m.group(1)
    # 优先提取引号字符串（处理 URL 含 // 被误判为注释的情况）
    qm = re.search(r'"([^"]*)"', line)
    if qm:
        return qm.group(1)
    # 非字符串：取第一个 token（去除行内注释）
    token = line.split('//')[0].strip().split()[0] if line.split('//')[0].strip() else None
    return token


def extract_int(src: str, name: str):
    v = extract_define(src, name)
    if v is None:
        return None
    # 支持 0x 前缀十六进制
    m = re.search(r'0[xX]([0-9a-fA-F]+)', v)
    if m:
        return int(m.group(1), 16)
    m = re.search(r'-?\d+', v)
    return int(m.group()) if m else None


def extract_changelog_latest_version(changelog: str):
    """从 CHANGELOG 提取最新已发布版本号（## [x.y.z] 格式）。"""
    m = re.search(r'^##\s*\[(\d+\.\d+\.\d+)\]', changelog, re.MULTILINE)
    return m.group(1) if m else None


def extract_changelog_unreleased_has_version_bump(changelog: str, target_ver: str):
    """检查 [未发布] 段是否提到目标版本号。"""
    unreleased = re.search(r'##\s*\[未发布\](.*?)(?=\n##\s*\[)', changelog, re.DOTALL)
    if not unreleased:
        return False
    return target_ver in unreleased.group(1)


def extract_js_range(src: str, key: str):
    m = re.search(rf'{re.escape(key)}:\s*\{{\s*min:\s*(-?\d+),\s*max:\s*(-?\d+)', src)
    return (int(m.group(1)), int(m.group(2))) if m else None


def extract_mock_limit(src: str, key: str):
    m = re.search(rf'"{re.escape(key)}"\s*:\s*\((-?\d+),\s*(-?\d+)\)', src)
    return (int(m.group(1)), int(m.group(2))) if m else None


# ============================ 读取文件 ============================
config_src = read(CONFIG_H)
radio_ctrl_src = read(RADIO_CTRL)
domain_src = read(DOMAIN_H)
config_store_src = read(CONFIG_STORE_C)
app_js_src = read(APP_JS)
app_main_src = read(APP_MAIN_C)
mock_src = read(MOCK_SERVER)
fit_analyzer_src = read(FIT_ANALYZER)
fit_reference = json.loads(read(FIT_REFERENCE))
requirements_test_src = read(REQUIREMENTS_TEST)
agents_src = read(AGENTS)
readme_src = read(README)
progress_src = read(PROGRESS)
changelog_src = read(CHANGELOG)
doc_index_src = read(DOC_INDEX)
project_context_src = read(PROJECT_CONTEXT)
wifi_rules_src = read(WIFI_RULES)
tech_ref_src = read(TECH_REF)
quickstart_src = read(QUICKSTART)
user_manual_src = read(USER_MANUAL)
nimble_rewrite_src = read(NIMBLE_REWRITE)
mpy_comparison_src = read(MPY_COMPARISON)
review_checklist_src = read(REVIEW_CHECKLIST)
hw_src = read(HW_CONSTRAINTS) if HW_CONSTRAINTS.exists() else ""
build_all_src = read(BUILD_ALL)
flash_latest_src = read(FLASH_LATEST)
quality_gate_src = read(QUALITY_GATE)
ble_selftest_src = read(BLE_SELFTEST)
stage3_conn_src = read(STAGE3_CONN_TEST)
ble_bikepower_src = read(BLE_BIKEPOWER_C)
wifi_portal_src = read(WIFI_PORTAL_C)
ble_scanner_src = read(BLE_SCANNER_C)
sdkconfig_defaults_src = read(SDKCONFIG_DEFAULTS)


# ============================ 1. 固件版本一致性 ============================
print(f"\n{TAG} [S1] 固件版本号一致性")

fw_ver = extract_define(config_src, "FIRMWARE_VERSION")
check(fw_ver is not None, "FIRMWARE_VERSION 已定义")
print(f"{TAG}   FIRMWARE_VERSION = {fw_ver}")

stable_ver = extract_define(config_src, "FIRMWARE_STABLE_VERSION")
fix_ver = extract_define(config_src, "FIRMWARE_FIX_VERSION")
check(stable_ver is not None and re.match(r'\d+\.\d+\.\d+', stable_ver),
      f"FIRMWARE_STABLE_VERSION 已定义为语义版本 (实际={stable_ver})")
check(fix_ver is not None and re.match(r'\d+\.\d+\.\d+', fix_ver),
      f"FIRMWARE_FIX_VERSION 已定义为语义版本 (实际={fix_ver})")
def parse_semver(s):
    m = re.match(r'(\d+)\.(\d+)\.(\d+)', s or "")
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)

check(fw_ver == fix_ver, f"FIRMWARE_VERSION({fw_ver}) 与修复版({fix_ver}) 对齐")
check(parse_semver(stable_ver) <= parse_semver(fw_ver),
      f"稳定版({stable_ver}) 不高于当前固件版本({fw_ver})")

latest_released = extract_changelog_latest_version(changelog_src)
print(f"{TAG}   CHANGELOG 最新已发布版本 = {latest_released}")

# 当前版本必须 > CHANGELOG 最新已发布版本（发版前未发布段含新版本）
if latest_released:
    cur = parse_semver(fw_ver)
    rel = parse_semver(latest_released)
    check(cur >= rel, f"固件版本 {fw_ver} >= CHANGELOG 最新发布 {latest_released}")

check(f"当前固件版本 v{fw_ver}" in agents_src or f"当前固件版本：v{fw_ver}" in agents_src,
      f"AGENTS.md 当前固件版本与 FIRMWARE_VERSION({fw_ver}) 一致")
check(f"当前固件版本：v{fw_ver}" in progress_src,
      f"PROGRESS.md 当前固件版本与 FIRMWARE_VERSION({fw_ver}) 一致")
check(f"当前固件版本为 `v{fw_ver}`" in tech_ref_src,
      f"技术参考当前固件版本与 FIRMWARE_VERSION({fw_ver}) 一致")
check(f"当前固件 v{fw_ver}" in project_context_src,
      f"project-context.md 当前固件版本与 FIRMWARE_VERSION({fw_ver}) 一致")

# DEVICE_NAME 一致性
device_name_cfg = extract_define(config_src, "DEVICE_NAME")
device_name_domain = extract_define(domain_src, "DEVICE_NAME_DEFAULT")
check(device_name_cfg == device_name_domain,
      f"DEVICE_NAME({device_name_cfg}) == DEVICE_NAME_DEFAULT({device_name_domain})")
check("BIKEPOWER_GIT_SHA" in config_src or "BIKEPOWER_GIT_SHA" in read(CONFIG_H.parent / "CMakeLists.txt"),
      "构建系统必须注入 BIKEPOWER_GIT_SHA")
check('string(TIMESTAMP BIKEPOWER_BUILD_TIME "%Y-%m-%d")' in read(CONFIG_H.parent / "CMakeLists.txt"),
      "编译日期必须固定 yyyy-MM-dd，不包含本地时区编码")
check("FIRMWARE_STABLE_VERSION" in build_all_src and "FIRMWARE_FIX_VERSION" in build_all_src,
      "Release 构建脚本必须读取稳定版和修复版")
check("git -C \"$PROJECT_DIR\" rev-parse --short HEAD" in build_all_src,
      "Release 构建脚本必须读取最后 Git 短提交 ID")
check("printf '%s-v%s.bin" in build_all_src,
      "Release 合并固件文件名包含板型与单一版本号")
check("bikepower-c-v${VERSION}.zip" in build_all_src,
      "Release 构建脚本必须生成包含双板型固件、测试报告和用户手册的总包")
check("zip -qr \"$PACKAGE_NAME\"" in build_all_src,
      "Release 构建脚本必须使用 zip 生成可直接分发的总包")
check("stable%s-fix%s" not in build_all_src,
      "Release 合并固件文件名不得重复拼接稳定版/修复版版本号")
check(" reconfigure" in flash_latest_src,
      "flash_latest.sh 必须在 build 前 reconfigure，刷新 BIKEPOWER_GIT_SHA/BIKEPOWER_BUILD_TIME")
check("sdkconfig.board.tmp" in flash_latest_src and "CMakeCache.txt" in flash_latest_src,
      "flash_latest.sh 必须清理 build_all.sh 后残留的临时板型 CMake 缓存")
check("--board generic|m5stamp" in flash_latest_src
      and "SDKCONFIG_DEFAULTS=\"$FLASH_DEFAULTS\"" in flash_latest_src
      and "CONFIG_BOARD_GENERIC_C3=y" in flash_latest_src
      and "CONFIG_BOARD_M5STAMP_C3=y" in flash_latest_src,
      "flash_latest.sh 必须显式选择烧录板型，避免 build_all.sh 后沿用最后板型")
check("BIKEPOWER_EXPECT_BOARD" in ble_selftest_src
      and '"generic": "generic-c3"' in ble_selftest_src
      and '"m5stamp": "m5stamp-c3"' in ble_selftest_src,
      "ble_selftest.py 必须支持显式板型期望，避免双板构建后误读 sdkconfig")
check("for cycle in (1, 2)" in stage3_conn_src
      and "scan_device(" in stage3_conn_src
      and "await client.disconnect()" in stage3_conn_src
      and "client.is_connected" in stage3_conn_src
      and "无串口时不阻断" in stage3_conn_src,
      "stage3_conn_test.py 必须执行两次独立扫描/连接/断开，串口日志仅作为增强证据")
check("CONFIG_BT_NIMBLE_NVS_PERSIST=y" in sdkconfig_defaults_src
      and "CONFIG_BT_NIMBLE_MAX_BONDS=4" in sdkconfig_defaults_src
      and "CONFIG_BT_NIMBLE_HS_PVCY=y" in sdkconfig_defaults_src
      and "CONFIG_BT_NIMBLE_HANDLE_REPEAT_PAIRING_DELETION=n" in sdkconfig_defaults_src,
      "sdkconfig.defaults 必须启用有界绑定/身份密钥恢复，禁止自动删除已有绑定")
check('#include "esp_random.h"' in app_main_src
      and '#include "domain_rng.h"' in app_main_src
      and "domain_rng_seed(esp_random())" in app_main_src,
      "app_main.c 必须用 ESP32 硬件随机数播种领域 RNG，避免每次启动重复同一骑行轨迹")

# WIFI_SSID_PREFIX 与 BLE 名同源（热点名后缀 = BLE 名后缀，运行时按 BT MAC 派生）
wifi_ssid_prefix = extract_define(config_src, "WIFI_SSID_PREFIX")
check(wifi_ssid_prefix == "BPW_",
      f"WIFI_SSID_PREFIX = BPW_ (实际={wifi_ssid_prefix})")
check(extract_define(config_src, "WIFI_SSID") is None,
      "不再定义固定 WIFI_SSID，避免手机 Captive Portal 缓存同名热点")
check("esp_read_mac(mac, ESP_MAC_BT)" in radio_ctrl_src,
      "radio_ctrl.c 用 BT MAC 派生热点后缀，与 BLE 名后缀同源")
check('WIFI_SSID_FORMAT' in radio_ctrl_src,
      "radio_ctrl.c 按 WIFI_SSID_FORMAT（BPW_XXXX）格式化热点名")
check(("WIFI_SSID_FORMAT" in radio_ctrl_src or "WIFI_SSID_PREFIX" in radio_ctrl_src) and "ap_ssid" in radio_ctrl_src,
      "radio_ctrl.c 使用 WIFI_SSID_FORMAT/PREFIX 生成实际 SSID")
check("ap_cfg.ap.ssid_len = strlen(ap_ssid)" in radio_ctrl_src,
      "radio_ctrl.c 的 ssid_len 使用实际 SSID 长度")
check("ssid=%s" in radio_ctrl_src and "ap_ssid" in radio_ctrl_src,
      "SoftAP 启动日志打印实际热点名")


# ============================ 2. 按钮时间阈值 ↔ README ============================
print(f"\n{TAG} [S2] 按钮时间阈值 ↔ README 描述")

short_press = extract_int(config_src, "SHORT_PRESS_MS")
hold_ms = extract_int(config_src, "WIFI_BTN_HOLD_MS")
confirm_ms = extract_int(config_src, "CONFIRM_WINDOW_MS")
auto_repeat = extract_int(config_src, "BTN_AUTO_REPEAT_MS")

check(short_press == 500, f"SHORT_PRESS_MS = 500 (实际={short_press})")
check(hold_ms == 2000, f"WIFI_BTN_HOLD_MS = 2000 (实际={hold_ms})")
check(confirm_ms == 3000, f"CONFIRM_WINDOW_MS = 3000 (实际={confirm_ms})")
check(auto_repeat == 200, f"BTN_AUTO_REPEAT_MS = 200 (实际={auto_repeat})")

# README 描述对齐
check("0.5s" in readme_src or "500ms" in readme_src, "README 含短按 0.5s/500ms 描述")
check(re.search(r'2\s*s|2000\s*ms', readme_src), "README 含长按 2s/2000ms 描述")
check(re.search(r'3\s*s|3000\s*ms', readme_src), "README 含确认窗口 3s/3000ms 描述")
check("20W" in readme_src or "20 W" in readme_src, "README 含调功步进 20W 描述")
check("200ms" in readme_src, "README 含自动重复 200ms 描述")


# ============================ 3. 调功步进单一来源 ============================
print(f"\n{TAG} [S3] 领域常量单一来源（不重复定义）")

# bikepower_config.h 应该 include domain_config.h 而非重复定义 POWER_STEP_W 等
check('#include "domain_config.h"' in config_src,
      "bikepower_config.h include domain_config.h（领域常量单一来源）")

# 检查 bikepower_config.h 没有重复定义 domain_config.h 的常量
domain_defines = re.findall(r'^#define\s+(\w+)', domain_src, re.MULTILINE)
config_defines = re.findall(r'^#define\s+(\w+)', config_src, re.MULTILINE)
duplicates = set(domain_defines) & set(config_defines)
# DEVICE_NAME_DEFAULT 在 domain，DEVICE_NAME 在 config，允许不同名
allowed_overlap = set()
real_duplicates = duplicates - allowed_overlap
check(len(real_duplicates) == 0,
      f"bikepower_config.h 与 domain_config.h 无重复定义 (重复={real_duplicates})")


# ============================ 3b. Mock/前端范围 ↔ 领域常量 ============================
print(f"\n{TAG} [S3b] Mock/前端范围 ↔ 领域常量")

range_expectations = {
    "power": (extract_int(domain_src, "POWER_MIN"), extract_int(domain_src, "POWER_MAX")),
    "cadence": (extract_int(domain_src, "CADENCE_MIN"), extract_int(domain_src, "CADENCE_MAX")),
    "heartrate": (extract_int(domain_src, "HR_MIN"), extract_int(domain_src, "HR_MAX")),
    "power_float": (extract_int(domain_src, "POWER_FLOAT_MIN"), extract_int(domain_src, "POWER_FLOAT_MAX")),
    "cadence_float": (extract_int(domain_src, "CADENCE_FLOAT_MIN"), extract_int(domain_src, "CADENCE_FLOAT_MAX")),
    "hr_float": (extract_int(domain_src, "HR_FLOAT_MIN"), extract_int(domain_src, "HR_FLOAT_MAX")),
    "power_step": (extract_int(domain_src, "POWER_STEP_MIN"), extract_int(domain_src, "POWER_STEP_MAX")),
    "weight": (extract_int(domain_src, "PROFILE_WEIGHT_MIN"), extract_int(domain_src, "PROFILE_WEIGHT_MAX")),
    "ftp": (extract_int(domain_src, "PROFILE_FTP_MIN"), extract_int(domain_src, "PROFILE_FTP_MAX")),
    "thr_hr": (extract_int(domain_src, "PROFILE_THR_HR_MIN"), extract_int(domain_src, "PROFILE_THR_HR_MAX")),
    "custom_wkg_low": (extract_int(domain_src, "CUSTOM_WKG_MIN"), extract_int(domain_src, "CUSTOM_WKG_MAX")),
    "custom_wkg_high": (extract_int(domain_src, "CUSTOM_WKG_MIN"), extract_int(domain_src, "CUSTOM_WKG_MAX")),
    "run_speed_x100": (extract_int(domain_src, "RUN_SPEED_X100_MIN"), extract_int(domain_src, "RUN_SPEED_X100_MAX")),
    "run_pace_float_sec": (extract_int(domain_src, "RUN_PACE_FLOAT_SEC_MIN"), extract_int(domain_src, "RUN_PACE_FLOAT_SEC_MAX")),
    "run_cadence": (extract_int(domain_src, "RUN_CADENCE_MIN"), extract_int(domain_src, "RUN_CADENCE_MAX")),
    "run_cadence_float": (extract_int(domain_src, "RUN_CADENCE_FLOAT_MIN"), extract_int(domain_src, "RUN_CADENCE_FLOAT_MAX")),
    "run_pace_low_sec": (extract_int(domain_src, "RUN_PACE_SEC_MIN"), extract_int(domain_src, "RUN_PACE_SEC_MAX")),
    "run_pace_high_sec": (extract_int(domain_src, "RUN_PACE_SEC_MIN"), extract_int(domain_src, "RUN_PACE_SEC_MAX")),
}

for key, expected in range_expectations.items():
    actual = extract_mock_limit(mock_src, key)
    check(actual == expected, f"tests/mock_server.py LIMITS[{key}] == {expected} (实际={actual})")

js_ranges = {
    "powerFloat": "power_float",
    "cadenceFloat": "cadence_float",
    "hrFloat": "hr_float",
    "runPaceFloat": "run_pace_float_sec",
    "runCadenceFloat": "run_cadence_float",
    "powerStepInput": "power_step",
}
groups_match = re.search(r"var floatGroups = (\[.*?\n  \]);", app_js_src, re.S)
float_ranges = {row[1]: (0, row[6]) for row in json.loads(groups_match.group(1))} if groups_match else {}
check("rules.push([g[1],0,g[6]" in app_js_src
      and "Number.isInteger(v) && v >= g[1] && v <= g[2]" in app_js_src
      and "!validationErrors().length" in app_js_src,
      "共享浮动范围必须用于保存前整数及上下限校验")
for js_key, domain_key in js_ranges.items():
    actual = float_ranges.get(js_key)
    if js_key == "powerStepInput":
        match = re.search(r'check\("powerStepInput",Number.isInteger\(c.powerStep\) && c.powerStep >= (\d+) && c.powerStep <= (\d+)', app_js_src)
        actual = tuple(map(int, match.groups())) if match else None
    expected = range_expectations[domain_key]
    check(actual == expected, f"main/web/app.js 校验范围 {js_key} == {expected} (实际={actual})")

power_float_default = extract_int(domain_src, "POWER_FLOAT_DEFAULT")
cadence_float_default = extract_int(domain_src, "CADENCE_FLOAT_DEFAULT")
check(
    "powerFloat:c.power_float" in app_js_src and "cadenceFloat:c.cadence_float" in app_js_src
    and "draft:null" in app_js_src,
    "main/web/app.js 初始草稿从设备配置读取，不重复硬编码领域默认值",
)
check(
    re.search(rf'"power_float"\s*:\s*{power_float_default}', mock_src)
    and re.search(rf'"cadence_float"\s*:\s*{cadence_float_default}', mock_src),
    "tests/mock_server.py 的功率/踏频浮动默认值与领域层一致",
)
check("fitparse>=1.2,<2" in requirements_test_src,
      "requirements-test.txt 固定声明 FIT 解析依赖")
check("hashlib.sha256(path.read_bytes()).hexdigest()" in fit_analyzer_src
      and 'get_messages("record")' in fit_analyzer_src
      and '"power_heartrate_best_lag_seconds"' in fit_analyzer_src,
      "FIT 分析脚本固定附件哈希并提取对齐时序与最佳心率滞后")
check(fit_reference.get("source", {}).get("sha256")
      == "bffc976d81b9985f688c988a62895d4407758eaba5db08fdb118dc5e0bddc051"
      and fit_reference.get("source", {}).get("aligned_count") == 4800,
      "真实骑行参考基准绑定指定 FIT SHA-256 与 4800 个对齐样本")
check(fit_reference.get("power", {}).get("ac1") == 0.9550639560242542
      and fit_reference.get("relationships", {}).get("power_heartrate_best_lag_seconds") == 38,
      "真实骑行参考基准保留功率自相关与38秒最佳心率滞后")

config_version = extract_int(domain_src, "CONFIG_VERSION")
check(config_version >= 15, f"CONFIG_VERSION 必须至少为 15 (实际={config_version})")
check(f"`CONFIG_VERSION = {config_version}`" in tech_ref_src,
      f"技术参考 schema 版本与 CONFIG_VERSION({config_version}) 一致")
check("v14→v15" in tech_ref_src,
      "技术参考必须记录 v14→v15 骑行速度字段迁移")
for macro in [
    "RUN_MODE_FIXED",
    "RUN_MODE_PACER",
    "RUN_PACER_JOG",
    "RUN_PACER_AEROBIC",
    "RUN_PACER_TEMPO",
    "RUN_PACER_INTERVAL",
    "RUN_PACER_CUSTOM",
    "RUN_CUSTOM_NAME_MAX",
]:
    check(macro in domain_src, f"domain_config.h 必须定义 {macro}")
for macro in [
    "NVS_KEY_RUN_MODE",
    "NVS_KEY_RUN_PACER",
    "NVS_KEY_RUN_PACE_LO",
    "NVS_KEY_RUN_PACE_HI",
    "NVS_KEY_RUN_CUSTOM_NAME",
]:
    check(macro in config_src and macro in read(ROOT / "main" / "nvs_store.c"),
          f"{macro} 必须在配置头与 nvs_store.c 中同步使用")
for field in [
    "run_mode",
    "run_pacer_type",
    "run_pace_low_sec",
    "run_pace_high_sec",
    "run_custom_name",
]:
    check(field in config_store_src and field in mock_src and field in app_js_src,
          f"{field} 必须贯通 config_store、mock 和前端")
removed_in_runtime_sources = [
    "run_incline_x10",
    "NVS_KEY_RUN_INCLINE",
    "RUN_INCLINE_X10",
    "FTMS_OP_SET_TARGET_INCLINATION",
    "APP_EVT_RUN_TARGET_INCLINE",
    "power_engine_set_run_incline",
    "running_engine_set_incline",
]
for label, src in [
    ("domain_config.h", domain_src),
    ("bikepower_config.h", config_src),
    ("config_store.c", config_store_src),
    ("wifi_portal.c", wifi_portal_src),
    ("ble_bikepower.c", ble_bikepower_src),
    ("app.js", app_js_src),
    ("mock_server.py", mock_src),
]:
    for removed in removed_in_runtime_sources:
        check(removed not in src, f"{label} 不应残留已删除跑步坡度字段/控制 {removed}")
for legacy_ver in sorted({int(v) for v in re.findall(r'c->schema_ver == (\d+)', config_store_src)}):
    check(f"v{legacy_ver}" in tech_ref_src,
          f"技术参考记录 v{legacy_ver} -> v{config_version} schema 迁移策略")
check("未知旧版本" in tech_ref_src and "默认配置" in tech_ref_src,
      "技术参考记录未知旧 schema 的默认回退策略")

# 踏频随功率兼容位（0x08）必须在设备门户与 Pages 都被编码并保留
check("BROADCAST_FIELD_CADENCE_WITH_POWER = 1 << 3" in domain_src,
      "domain_config.h 定义 CADENCE_WITH_POWER = 1<<3")
check("#define BROADCAST_MASK_DEFAULT (BROADCAST_FIELD_ALL | BROADCAST_FIELD_CADENCE_WITH_POWER)" in domain_src,
      "默认广播掩码开启踏频随功率且不改变数据位集合")
check("c->broadcast_mask = BROADCAST_MASK_DEFAULT;" in config_store_src
      and "e->broadcast_mask = BROADCAST_MASK_DEFAULT;" in read(ROOT / "components/bikepower_domain/power_engine.c")
      and "g_broadcast_mask = BROADCAST_MASK_DEFAULT;" in ble_bikepower_src,
      "配置、引擎与BLE初始默认广播使用同一常量")
check('"broadcast_mask": 15' in mock_src and extract_mock_limit(mock_src, "broadcast_mask") == (1, 15),
      "mock初始掩码及保存范围包含兼容位")
check("BROADCAST_MASK_DEFAULT=15" in tech_ref_src and "默认开启“踏频随功率”" in user_manual_src,
      "技术参考与手册记录新配置默认开启踏频随功率")
check((1 << 3) <= 0xFF and "broadcast_mask &= BROADCAST_FIELD_VALID" in config_store_src,
      "config_store.c 按 BROADCAST_FIELD_VALID 归一化广播位")
check("data-cadence-bundle" in app_js_src and "cadenceWithPower" in app_js_src,
      "设备门户 app.js 必须保留兼容位草稿与编码")
pages_src = read(ROOT / "tools" / "web" / "ble-monitor.html")
check("cfg-broadcast-cadence-bundle" in pages_src,
      "Pages 配置表单必须提供踏频随功率复选框")
check("cadenceWithPower:cadenceBundle" in pages_src
      and "((cadenceBundle&&broadcastPower&&broadcastCadence)?8:0)" in pages_src,
      "Pages collectConfigForm 必须把兼容位并入 broadcast_mask，不能只重组 bit0-2")
check("踏频随功率需要同时启用功率和踏频" in pages_src,
      "Pages 校验必须拒绝孤立兼容位，避免勾选后被静默丢弃")
check('check("broadcastOptionsSummary",!c.broadcast.cadenceWithPower || (c.broadcast.power && c.broadcast.cadence)' in app_js_src,
      "设备门户保存前必须拒绝孤立兼容位")
check("state.draft.broadcast.cadenceWithPower = false" in app_js_src
      and 'querySelector("[data-cadence-bundle]")' in app_js_src,
      "设备门户取消功率或踏频时必须同步清除兼容位勾选")
check("state.draft.broadcast.power || state.draft.broadcast.cadence || state.draft.broadcast.heart" in app_js_src,
      "设备门户“至少一项广播”必须只统计真实数据位，不含兼容位")


# ============================ 4. WiFi AP 凭证一致性 ============================
print(f"\n{TAG} [S4] WiFi AP 凭证一致性")

wifi_password = extract_define(config_src, "WIFI_PASSWORD")
check(wifi_password == "12345678", f"WIFI_PASSWORD = 12345678 (实际={wifi_password})")

captive_host = extract_define(config_src, "CAPTIVE_PORTAL_HOST")
check(captive_host == "192.168.4.1", f"CAPTIVE_PORTAL_HOST = 192.168.4.1 (实际={captive_host})")
check("192.168.4.1" in readme_src, "README 含网关 192.168.4.1")

wifi_shutdown = extract_int(config_src, "WIFI_SHUTDOWN_MS")
check(wifi_shutdown == 300000, f"WIFI_SHUTDOWN_MS = 300000 (实际={wifi_shutdown})")


# ============================ 4b. 用户文档配网描述一致性 ============================
print(f"\n{TAG} [S4b] 用户文档配网描述一致性")

check(f"v{fw_ver}" in user_manual_src,
      f"docs/user/02-user-manual.md 固件版本 v{fw_ver} 与 FIRMWARE_VERSION 一致")

legacy_wifi_phrases = [
    "保存并重启",
    "设备关闭蓝牙",
    "设备自动重启并恢复蓝牙模式",
    "保存后等设备重启",
    "配网时会暂时关闭 BLE",
    "配网完成后设备重启",
]
user_wifi_docs = {
    "docs/user/01-quickstart.md": quickstart_src,
    "docs/user/02-user-manual.md": user_manual_src,
}
for doc_name, doc_src in user_wifi_docs.items():
    for phrase in legacy_wifi_phrases:
        check(phrase not in doc_src, f"{doc_name} 不含旧版普通配网短语：{phrase}")


# ============================ 4c. 开发者文档配网策略一致性 ============================
print(f"\n{TAG} [S4c] 开发者文档配网策略一致性")

legacy_dev_wifi_phrases = [
    "默认仍采用“配网时停 BLE”",
    "默认仍建议配网时停 BLE",
    "当前项目规则已经把“进入 WiFi 配网前停止 BLE”",
    "保存重启",
    "二者不能同时 init",
    "先停 BLE → 延时 200ms → 启 WiFi",
]
dev_wifi_docs = {
    "docs/archive/01-cidf-nimble-rewrite.md": nimble_rewrite_src,
    "docs/archive/03-review-checklist.md": review_checklist_src,
}
for doc_name, doc_src in dev_wifi_docs.items():
    for phrase in legacy_dev_wifi_phrases:
        check(phrase not in doc_src, f"{doc_name} 不含旧版开发者配网结论：{phrase}")


# ============================ 4d. 技术栈版本文档一致性 ============================
print(f"\n{TAG} [S4d] 技术栈版本文档一致性")

check("ESP-IDF v5.5.1" not in mpy_comparison_src,
      "docs/archive/02-micropython-vs-c-comparison.md 不含过时 ESP-IDF v5.5.1")
check("ESP-IDF v5.5.4" in mpy_comparison_src,
      "docs/archive/02-micropython-vs-c-comparison.md 含当前 ESP-IDF v5.5.4")
check("建议改为 v5.5.4" not in review_checklist_src,
      "docs/archive/03-review-checklist.md 不再以未完成语气建议修复 sdkconfig 版本注释")


# ============================ 4e. 文档索引阶段范围一致性 ============================
print(f"\n{TAG} [S4e] 文档索引阶段范围一致性")

check("阶段 0-9 完成情况" not in doc_index_src,
      "docs/INDEX.md 不含过时阶段 0-9 项目进度描述")
check("](../PROGRESS.md)" in doc_index_src,
      "docs/INDEX.md 链接当前项目进度，阶段清单由 PROGRESS 维护")
check(not DOCS_SUPERPOWERS.exists(),
      "docs/superpowers 工作目录已归档，不应重新出现")
check(WIKI_HOME.is_file() and "wiki/00-home.md" in doc_index_src,
      "Code Wiki 首页使用小写 kebab-case 路径并已收录索引")
check(PROTOCOL_DESIGN.is_file() and "archive/14-top5-protocol-stability-design.md" in doc_index_src,
      "已完成 Top 5 协议稳定性设计位于 archive 并已收录索引")
check(REVIEW_AND_OPTIMIZATION.is_file() and "archive/19-project-review-and-optimization.md" in doc_index_src,
      "历史项目复审与优化清单位于 archive 并已收录索引")
docs_with_local_urls = []
broken_doc_links = []
for markdown_path in DOCS_ROOT.rglob("*.md"):
    markdown_src = read(markdown_path)
    if re.search(r"\]\(\s*file://", markdown_src):
        docs_with_local_urls.append(str(markdown_path.relative_to(ROOT)))
    for raw_target in re.findall(r"!?\[[^]]*\]\(([^)]+)\)", markdown_src):
        target = raw_target.strip().strip("<>")
        if not target or target.startswith(("#", "http://", "https://", "mailto:")):
            continue
        relative_target = target.split("#", 1)[0].split("?", 1)[0]
        if relative_target and not (markdown_path.parent / relative_target).resolve().exists():
            broken_doc_links.append(
                f"{markdown_path.relative_to(ROOT)} -> {raw_target}"
            )
check(not docs_with_local_urls,
      f"docs Markdown 不含本机 file:// 链接 (实际={docs_with_local_urls})")
check(not broken_doc_links,
      f"docs Markdown 仓库内相对链接目标存在 (失效={broken_doc_links})")
check("archive/10-project-optimization-design.md" in doc_index_src
      and "archive/11-project-optimization-plan.md" in doc_index_src,
      "docs/INDEX.md 收录历史项目优化计划归档入口")


# ============================ 4f. 当前实现事实防漂移 ============================
print(f"\n{TAG} [S4f] 当前实现事实防漂移")

running_mode_doc = read(ROOT / "docs" / "dev" / "04-running-mode-compatibility.md")
coverage_doc = read(ROOT / "docs" / "dev" / "03-test-coverage-analysis.md")
check("内嵌 snprintf HTML 分块发送" not in progress_src,
      "PROGRESS.md 不应把当前门户描述为旧版 C 内嵌 HTML")
check("前端三件套 `main/web/`" in progress_src and "scripts/inline_static.py" in progress_src,
      "PROGRESS.md 必须描述当前 main/web 前端三件套与 inline_static.py 架构")
check("`/config`" not in progress_src and "`/draft`" not in progress_src and "`/ui/module`" not in progress_src,
      "PROGRESS.md 不应保留当前已废弃的旧门户路由")
check("当前固件升级走电脑端网页烧录" in progress_src and "手机端不支持烧录" in progress_src,
      "PROGRESS.md 必须说明当前升级走电脑端网页烧录且手机端不支持")
check("尚未实现固件改动" not in running_mode_doc,
      "docs/dev/04-running-mode-compatibility.md 不应继续标注跑步模式尚未实现")
check(f"当前固件基线：BikePower C v{fw_ver}" in running_mode_doc,
      f"docs/dev/04-running-mode-compatibility.md 当前固件基线与 FIRMWARE_VERSION({fw_ver}) 一致")
check(f"版本：v{fw_ver}" in coverage_doc,
      f"docs/dev/03-test-coverage-analysis.md 版本与 FIRMWARE_VERSION({fw_ver}) 一致")
routes_match = re.search(r"httpd_uri_t routes\[\]\s*=\s*\{(.*?)\n\s*\};", wifi_portal_src, re.DOTALL)
route_table_src = routes_match.group(1) if routes_match else ""
route_count = route_table_src.count(".uri =")
captive_route_count = route_table_src.count(".handler = captive_portal_detect_handler")
business_route_count = route_count - captive_route_count
check(route_count == 23 and business_route_count == 13 and captive_route_count == 10,
      f"wifi_portal.c 路由数为 13 个业务 + 10 个 Captive (实际={business_route_count}+{captive_route_count})")
check("已注册业务路由 13 个，另有 10 个 Captive Portal 探测路由" in tech_ref_src,
      "技术参考路由计数与实现一致")
check("13 个业务路由 + 10 个 Captive Portal 探测路由" in wifi_rules_src,
      "WiFi 规则路由计数与实现一致")
check('"diff", "--check"' in quality_gate_src,
      "quality_gate.py 必须检查工作区 whitespace")
check('"show", "--check", "--format=", "HEAD"' in quality_gate_src,
      "quality_gate.py 必须在工作区 clean 时检查最近提交 whitespace")


# ============================ 5. BLE 通知间隔一致性 ============================
print(f"\n{TAG} [S5] BLE 通知间隔一致性")

notify_ms = extract_int(config_src, "BLE_NOTIFY_INTERVAL_MS")
check(notify_ms == 1000, f"BLE_NOTIFY_INTERVAL_MS = 1000 (实际={notify_ms})")

advert_ms = extract_int(config_src, "BLE_ADVERTISING_INTERVAL_MS")
check(advert_ms == 100, f"BLE_ADVERTISING_INTERVAL_MS = 100 (实际={advert_ms})")


# ============================ 7. 内存阈值一致性 ============================
print(f"\n{TAG} [S6] 内存阈值一致性")

heap_warn = extract_int(config_src, "HEAP_WARN_BYTES")
heap_crit = extract_int(config_src, "HEAP_CRIT_BYTES")
check(heap_warn == 81920, f"HEAP_WARN_BYTES = 81920 (实际={heap_warn})")
check(heap_crit == 20480, f"HEAP_CRIT_BYTES = 20480 (实际={heap_crit})")

# hardware-constraints.md 应提到堆健康阈值（80KB 与 HEAP_WARN 对齐）
if hw_src:
    check("80KB" in hw_src or "80 KB" in hw_src or "81920" in hw_src,
          "hardware-constraints.md 提到堆健康阈值 80KB")


# ============================ 7. 任务栈大小合理性 ============================
print(f"\n{TAG} [S7] 任务栈大小合理性")

for stk_name in ["TASK_STACK_BTN", "TASK_STACK_LED", "TASK_STACK_DNS", "TASK_STACK_HTTPD"]:
    v = extract_int(config_src, stk_name)
    check(v is not None and v >= 1024, f"{stk_name} >= 1024 (实际={v})")

httpd_stack = extract_int(config_src, "TASK_STACK_HTTPD")
check(httpd_stack == 12288, f"TASK_STACK_HTTPD = 12288 (实际={httpd_stack})")

check("CONFIG_ESP_COEX_SW_COEXIST_ENABLE=y" in sdkconfig_defaults_src,
      "sdkconfig.defaults 启用 CONFIG_ESP_COEX_SW_COEXIST_ENABLE")

http_retry = extract_int(config_src, "HTTP_RECV_TIMEOUT_RETRIES")
ble_stop_wait = extract_int(config_src, "BLE_STOP_LOCK_WAIT_MS")
ble_scan_wait = extract_int(config_src, "BLE_SCAN_LOCK_WAIT_MS")
check(http_retry == 3, f"HTTP_RECV_TIMEOUT_RETRIES = 3 (实际={http_retry})")
check(ble_stop_wait == 100, f"BLE_STOP_LOCK_WAIT_MS = 100 (实际={ble_stop_wait})")
check(ble_scan_wait == 5, f"BLE_SCAN_LOCK_WAIT_MS = 5 (实际={ble_scan_wait})")
check("HTTPD_SOCK_ERR_TIMEOUT" in wifi_portal_src and "HTTP_RECV_TIMEOUT_RETRIES" in wifi_portal_src,
      "wifi_portal.c 对 HTTPD_SOCK_ERR_TIMEOUT 做有限重试")
check("xSemaphoreTake(g_notify_lock, portMAX_DELAY)" not in ble_bikepower_src and "BLE_STOP_LOCK_WAIT_MS" in ble_bikepower_src,
      "ble_bikepower_stop 不无限等待通知锁")
check("xSemaphoreTake(" not in ble_scanner_src and "portENTER_CRITICAL" in ble_scanner_src,
      "ble_scanner 回调不无限等待扫描锁")


# ============================ 8. FTMS OpCode 唯一性 ============================
print(f"\n{TAG} [S8] FTMS OpCode 值不冲突")

ftms_ops = {
    "FTMS_OP_REQUEST_CONTROL": extract_int(config_src, "FTMS_OP_REQUEST_CONTROL"),
    "FTMS_OP_RESET": extract_int(config_src, "FTMS_OP_RESET"),
    "FTMS_OP_SET_TARGET_SPEED": extract_int(config_src, "FTMS_OP_SET_TARGET_SPEED"),
    "FTMS_OP_SET_TARGET_POWER": extract_int(config_src, "FTMS_OP_SET_TARGET_POWER"),
    "FTMS_OP_START_RESUME": extract_int(config_src, "FTMS_OP_START_RESUME"),
    "FTMS_OP_STOP_PAUSE": extract_int(config_src, "FTMS_OP_STOP_PAUSE"),
}
values = [v for v in ftms_ops.values() if v is not None]
check(len(values) == len(set(values)), f"FTMS OpCode 值唯一 (实际={values})")
check(ftms_ops["FTMS_OP_SET_TARGET_SPEED"] == 0x02,
      f"FTMS_OP_SET_TARGET_SPEED = 0x02 (实际={ftms_ops['FTMS_OP_SET_TARGET_SPEED']})")
check(extract_int(config_src, "FTMS_TREADMILL_CHAR_UUID") == 0x2ACD,
      f"FTMS_TREADMILL_CHAR_UUID = 0x2ACD (实际={extract_int(config_src, 'FTMS_TREADMILL_CHAR_UUID')})")
running_gatt = re.search(r"static const struct ble_gatt_svc_def running_gatt_svcs\[\].*?;\n\nstatic", ble_bikepower_src, re.S)
running_gatt_src = running_gatt.group(0) if running_gatt else ""
check("FTMS_SERVICE_UUID" in running_gatt_src and "FTMS_TREADMILL_CHAR_UUID" in running_gatt_src,
      "running profile GATT 表包含 FTMS Treadmill Data")
check("BLE_GATT_CHR_F_INDICATE" in running_gatt_src and "BLE_GATT_CHR_F_NOTIFY" not in running_gatt_src.split("FTMS_CONTROL_POINT_CHAR_UUID", 1)[1].split("FTMS_STATUS_CHAR_UUID", 1)[0],
      "running FTMS Control Point 使用 indicate 响应，不使用 notify")
check("g_ftms_treadmill_handle" in ble_bikepower_src and "g_ftms_treadmill_buf" in ble_bikepower_src,
      "ble_bikepower.c 维护 FTMS Treadmill 通知句柄和缓冲区")
check("FTMS_TREADMILL_UUID" in ble_selftest_src and "parse_treadmill" in ble_selftest_src,
      "ble_selftest.py 覆盖 FTMS Treadmill Data 发现和解析")
check("g_ftms_cycling_feature_buf" in ble_bikepower_src and "g_ftms_running_feature_buf" in ble_bikepower_src,
      "FTMS Feature 必须按 cycling/running profile 分开声明")
adv_block = re.search(r"ble_uuid16_t adv_uuids\[\d+\];.*?fields\.uuids16", ble_bikepower_src, re.S)
adv_block_src = adv_block.group(0) if adv_block else ""
check(adv_block_src.count("BLE_UUID16_INIT(FTMS_SERVICE_UUID)") >= 2,
      "cycling 与 running 广播 UUID 都必须包含 FTMS，便于可控训练器入口发现")
check("BLE_UUID16_INIT(HR_SERVICE_UUID)" in adv_block_src,
      "scan response 广播必须包含 HRS UUID")
check("read_gatt_char(FTMS_FEATURE_UUID)" in ble_selftest_src
      and "FTMS Feature" in ble_selftest_src,
      "ble_selftest.py 必须读取并校验 FTMS Feature")


# ============================ 9. 板型枚举完整性 ============================
print(f"\n{TAG} [S9] 板型枚举完整性")

check("BOARD_GENERIC_C3" in config_src, "BOARD_GENERIC_C3 枚举存在")
check("BOARD_M5STAMP_C3" in config_src, "BOARD_M5STAMP_C3 枚举存在")
check("BOARD_TYPE_COUNT" in config_src, "BOARD_TYPE_COUNT 哨兵存在")

btn_generic = extract_int(config_src, "BTN_PIN_GENERIC")
btn_m5stamp = extract_int(config_src, "BTN_PIN_M5STAMP")
check(btn_generic == 9, f"BTN_PIN_GENERIC = 9 (实际={btn_generic})")
check(btn_m5stamp == 3, f"BTN_PIN_M5STAMP = 3 (实际={btn_m5stamp})")

led_generic = extract_int(config_src, "LED_PIN_GENERIC")
led_m5stamp = extract_int(config_src, "LED_PIN_M5STAMP")
check(led_generic == 12, f"LED_PIN_GENERIC = 12 (实际={led_generic})")
check(led_m5stamp == 2, f"LED_PIN_M5STAMP = 2 (实际={led_m5stamp})")


# ============================ 10. NVS key 长度限制 ============================
print(f"\n{TAG} [S10] NVS key 长度 <= 15（ESP-IDF 限制）")

nvs_keys = re.findall(r'^#define\s+(NVS_KEY_\w+)\s+"([^"]+)"', config_src, re.MULTILINE)
for key_name, key_val in nvs_keys:
    check(len(key_val) <= 15, f"NVS key {key_name}='{key_val}' 长度 <= 15 (实际={len(key_val)})")


# ============================ 结果汇总 ============================
print(f"\n{TAG} =============================")
print(f"{TAG} 结果: {g_pass} 通过, {g_fail} 失败")
if g_fail > 0:
    print(f"{TAG} 失败项:")
    for f in failures:
        print(f"{TAG}   - {f}")
    sys.exit(1)
print(f"{TAG} 全绿")
sys.exit(0)
