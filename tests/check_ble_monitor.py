#!/usr/bin/env python3
"""BLE 浏览器监控客户端静态门禁。

检查本地 Web Bluetooth 监控页面和本地服务入口是否存在，并覆盖自动重连、
骑行/跑步数据解析、异常检测和导出能力。
"""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "tools" / "web" / "ble-monitor.html"
EXPERIENCE_JS = ROOT / "tools" / "web" / "pages-experience.js"
EXPERIENCE_CSS = ROOT / "tools" / "web" / "pages-experience.css"
DEVICE_STATUS_JS = ROOT / "tools" / "web" / "device-status.js"
DEVICE_STATUS_CSS = ROOT / "tools" / "web" / "device-status.css"
VIDEO = ROOT / "tools" / "web" / "usage-demo.mp4"
POSTER = ROOT / "tools" / "web" / "usage-demo-poster.jpg"
VIDEO_LIGHT = ROOT / "tools" / "web" / "usage-demo-light.mp4"
POSTER_LIGHT = ROOT / "tools" / "web" / "usage-demo-poster-light.jpg"
SERVER = ROOT / "scripts" / "tools" / "serve_ble_monitor.py"
TESTS_README = ROOT / "tests" / "README.md"
QUALITY_GATE = ROOT / "scripts" / "tools" / "quality_gate.py"
SITE_BUILDER = ROOT / "scripts" / "tools" / "prepare_web_flash_site.py"
SITE_BUILDER_TEST = ROOT / "tests" / "test_prepare_web_flash_site.py"
PAGES_WORKFLOW = ROOT / ".github" / "workflows" / "deploy-web-tools.yml"
AGENT_PROMPT = ROOT / "tools" / "web" / "agent-prompt.js"
FLASH_SKILL = ROOT / ".trae" / "skills" / "bikepower-flash" / "SKILL.md"
FLASH_SKILL_SCRIPT = ROOT / ".trae" / "skills" / "bikepower-flash" / "scripts" / "flash.py"

TAG = "[ble-monitor-check]"


def check(condition, message, failures):
    if condition:
        print(f"{TAG} PASS {message}")
    else:
        failures.append(message)
        print(f"{TAG} FAIL {message}")


def mp4_faststart(path):
    data = path.read_bytes()
    moov = data.find(b"moov")
    mdat = data.find(b"mdat")
    return 0 <= moov < mdat


def main():
    failures = []
    check(HTML.is_file(), "存在 tools/web/ble-monitor.html", failures)
    check(EXPERIENCE_JS.is_file(), "存在 tools/web/pages-experience.js", failures)
    check(EXPERIENCE_CSS.is_file(), "存在 tools/web/pages-experience.css", failures)
    check(DEVICE_STATUS_JS.is_file(), "存在 tools/web/device-status.js", failures)
    check(DEVICE_STATUS_CSS.is_file(), "存在 tools/web/device-status.css", failures)
    check(VIDEO.is_file() and 1_000_000 < VIDEO.stat().st_size < 4_000_000,
          "暗色使用演示视频存在且控制在网页版 4 MB 内", failures)
    check(POSTER.is_file() and POSTER.stat().st_size > 10_000, "存在使用演示视频封面资源", failures)
    check(VIDEO_LIGHT.is_file() and 1_000_000 < VIDEO_LIGHT.stat().st_size < 4_000_000,
          "亮色使用演示视频存在且控制在网页版 4 MB 内", failures)
    check(POSTER_LIGHT.is_file() and POSTER_LIGHT.stat().st_size > 10_000, "存在亮色使用演示视频封面资源", failures)
    if VIDEO.is_file() and VIDEO_LIGHT.is_file():
        check(mp4_faststart(VIDEO) and mp4_faststart(VIDEO_LIGHT),
              "两份演示视频 moov 位于 mdat 前，支持首字节即起播", failures)
    check(SERVER.is_file(), "存在 scripts/tools/serve_ble_monitor.py", failures)
    check(SITE_BUILDER.is_file(), "存在网页刷写站点生成器", failures)
    check(SITE_BUILDER_TEST.is_file(), "存在网页刷写站点离线回归", failures)
    check(PAGES_WORKFLOW.is_file(), "存在 GitHub Pages 部署工作流", failures)
    check(AGENT_PROMPT.is_file(), "存在刷写提示词复制模块", failures)
    check(FLASH_SKILL.is_file(), "存在 bikepower-flash 技能文档", failures)
    check(FLASH_SKILL_SCRIPT.is_file(), "存在 bikepower-flash 自动刷写脚本", failures)
    if failures:
        print(f"{TAG} 结果: {len(failures)} 失败")
        return 1

    html = HTML.read_text(encoding="utf-8")
    experience_js = EXPERIENCE_JS.read_text(encoding="utf-8")
    experience_css = EXPERIENCE_CSS.read_text(encoding="utf-8")
    device_status_js = DEVICE_STATUS_JS.read_text(encoding="utf-8")
    device_status_css = DEVICE_STATUS_CSS.read_text(encoding="utf-8")
    server = SERVER.read_text(encoding="utf-8")
    tests_readme = TESTS_README.read_text(encoding="utf-8")
    quality_gate = QUALITY_GATE.read_text(encoding="utf-8")
    site_builder = SITE_BUILDER.read_text(encoding="utf-8")
    pages_workflow = PAGES_WORKFLOW.read_text(encoding="utf-8")
    agent_prompt = AGENT_PROMPT.read_text(encoding="utf-8")
    flash_skill = FLASH_SKILL.read_text(encoding="utf-8") if FLASH_SKILL.is_file() else ""
    flash_skill_script = FLASH_SKILL_SCRIPT.read_text(encoding="utf-8") if FLASH_SKILL_SCRIPT.is_file() else ""

    required_html_tokens = [
        ("navigator.bluetooth.requestDevice", "支持首次授权选择 BikePower 设备"),
        ("filters:[...CYCLING_SERVICE_FILTERS", "首次选择覆盖运动服务及明确授权的参考服务"),
        ("CYCLING_SERVICE_SET.has", "连接后复核运动或明确授权的参考 GATT 服务"),
        ("navigator.bluetooth.getDevices", "支持已授权设备自动重连"),
        ("watchAdvertisements", "刷新后等待已授权设备重新广播再自动连接"),
        ("LAST_DEVICE_KEY", "记住上次连接的设备并优先自动连接"),
        ("BroadcastChannel", "多标签页通过 BroadcastChannel 关联同一设备"),
        ("initAutoLink();", "页面加载后启动自动连接与跨标签页关联"),
        ("id=\"autolink-enabled\"", "提供自动连接开关"),
        ("7a5a0008-4c7a-4f2a-9b3e-6d1f4a8c0b21", "声明设备身份覆盖特征 UUID"),
        ("openTemplateWriter", "模板可写入开发板身份信息"),
        ("performIdentityWrite", "身份写入后回读确认 NVS 落盘"),
        ("saveAsTemplate(rec,true)", "比对页复制为模板后直接进入写入流程"),
        ("function classifyDeviceRole", "按 GATT 私有服务识别开发板角色，不依赖设备名"),
        ("BikePower 开发板 · 旧固件", "识别缺少身份覆盖特征的旧固件开发板"),
        ('id="compare-flow"', "比对页提供三步写入流程指示"),
        ("addCurrentToCompare", "比对页可加入实时监控中已连接的设备"),
        ('id="ch16"', "手册包含设备比对与模板写入章节"),
        ("applyRoute();", "启动时按地址路由，默认停留最简首页"),
        ("routeFromHash", "工具页支持 #/monitor 等独立链接"),
        ('id="connect-gate"', "连接操作提供蓝牙连接门，首次手册优先阅读"),
        ("initLinkUi();", "启动时初始化连接胶囊与工具可见性"),
        ('id="link-capsule"', "右上角常驻蓝牙连接状态胶囊"),
        ("gateSuccess", "连接成功后关闭连接门并解锁蓝牙工具"),
        ("pendingBleMode", "未连接时 BLE 深链先回首页，连接后再进入工具"),
        ('class="mode-btn nav-link nav-ble"', "BLE 导航仅在连接后显示"),
        ('id="serial-scope"', "刷写页声明 USB 串口仅用于刷写"),
        ("GATE_SKIP_KEY", "可选择稍后连接且本会话不再打扰"),
        ("decodeGattValue", "GATT 特征值解析为中文可读数值"),
        ("GATT_CHAR_CN", "GATT 特征码附中文名称与说明"),
        ("setInterval(checkAnomalies", "周期检测通知中断等异常"),
        ("ANOMALY_LIMITS", "集中定义异常阈值"),
        ("parseCyclingPower", "解析 CPS 功率通知"),
        ("parseHeartRate", "解析 HRS 心率通知"),
        ("parseCsc", "解析 CSC 踏频通知"),
        ("function parseCsc(rec,view)", "CSC 解析显式接收设备上下文"),
        ("const c=parseCsc(rec,view)", "CSC 通知传入设备上下文，避免运行时引用错误"),
        ("parseIndoorBike", "解析 FTMS Indoor Bike 通知"),
        ("result.power", "FTMS 解析按当前固件变长数据提取功率"),
        ("result.cadence", "FTMS 解析可同步踏频字段"),
        ("flags & 0x0040", "FTMS 仅在 Instantaneous Power Present 时解析功率"),
        ("parseRsc", "解析 RSC 跑步通知"),
        ("distanceDm / 10", "RSC 累计距离按 0.1m 单位换算"),
        ("recordAnomaly", "异常统一计数和日志"),
        ("downloadReport", "支持导出监控报告"),
        ("switchMode('connect')", "导航提供实时监控主任务入口"),
        ('id="trace-power"', "实时功率轨迹由设备通知驱动"),
        ("HISTORY_RETENTION_MS", "曲线历史按会话长期保留而非固定 30 秒截断"),
        ("HISTORY_MAX_SAMPLES", "曲线历史设置浏览器内存上限"),
        ("TRACE_RANGE_OPTIONS", "支持 30 秒、2 分钟、10 分钟与全程时间范围"),
        ("renderTraceXAxis", "X 轴随会话时长动态生成刻度"),
        ("inspectTraceAtPointer", "支持指针查看曲线具体时间点数值"),
        ("handleTraceKey", "支持键盘逐点检查曲线数值"),
        ("toggleTracePause", "支持暂停和继续图表跟随"),
        ("toggleTraceSeries", "支持独立显示或隐藏功率、踏频和心率"),
        ("summarizeSeries", "显示可见区间最小值、平均值和最大值"),
        ("downsampleTracePoints", "长会话曲线绘制前执行保峰降采样"),
        ("downloadSignalCsv", "支持导出完整会话 CSV"),
        ("7a5a0000-4c7a-4f2a-9b3e-6d1f4a8c0b21", "声明 BikePower 配置服务 UUID"),
        ("CONFIG_GROUPS", "配置按基础五组及可选 Bridge 组读写"),
        ("readDeviceConfig", "连接后读取开发板全部配置"),
        ("saveDeviceConfig", "支持编辑并保存开发板配置"),
        ("makeConfigBegin", "保存前建立带 revision 的配置事务"),
        ("makeConfigCommit", "完整写入配置组后提交事务"),
        ("waitForConfigResponse", "等待设备端事务与 NVS 保存结果"),
        ("configsEqual", "使用协议编码比较配置脏状态"),
        ('id="config-error-summary"', "配置校验提供可聚焦错误摘要"),
        ("保存到设备", "配置编辑器提供显式保存操作"),
        ("全部配置已写入开发板 NVS", "仅在设备确认 NVS 成功后反馈保存成功"),
        ("重新连接后才能读取或保存", "断连后禁用设备配置操作并提示重连"),
        ("服务结构已变化，页面将断开连接", "Profile 或广播变化后提示 GATT 重建断连"),
        ("已断开 · 历史保留", "设备断开后保留会话曲线和统计"),
        ("notificationGapText", "展示各服务的真实通知新鲜度"),
        ("escapeHtml", "转义蓝牙设备与 GATT 动态字段"),
        ("00001818-0000-1000-8000-00805f9b34fb", "包含 Cycling Power Service UUID"),
        ("00001814-0000-1000-8000-00805f9b34fb", "包含 Running Speed and Cadence Service UUID"),
        ("00001826-0000-1000-8000-00805f9b34fb", "包含 Fitness Machine Service UUID"),
        ("0000180d-0000-1000-8000-00805f9b34fb", "包含 Heart Rate Service UUID"),
        ("0000180a-0000-1000-8000-00805f9b34fb", "包含 Device Information Service UUID"),
        ("esp-web-install-button", "集成 ESP Web Tools 刷写组件"),
        ("./flash-session.js", "通过独立会话模块加载锁定同源 ESP Web Tools，版本与闭包另有单测"),
        ("installEspWebToolsTheme", "ESP Web Tools 动态弹窗接入 BikePower 主题兼容层"),
        ("bikepower-flash-helper", "安装进度弹窗提供中文小白说明"),
        ("--md-sys-color-surface", "安装进度弹窗使用 BikePower 暗色表面令牌"),
        ('webInstallerReady=!!window.BikePowerFlash', "根据安全会话和Web Serial判断准备能力，组件加载失败由阶段提示"),
        ("./agent-prompt.js", "加载刷写提示词复制模块"),
        ('id="copy-agent-prompt"', "刷写页提供复制刷写提示词按钮"),
        ('id="mg-copy-agent-prompt"', "移动首页提供复制刷写提示词按钮"),
        ("copyAgentPrompt()", "复制按钮调用刷写提示词"),
        ("./firmware/latest.json", "自动读取部署生成的最新固件索引"),
        ('value="generic-c3"', "支持通用 ESP32-C3 固件"),
        ("renderSelectedFirmware", "板型切换会更新刷写 manifest"),
        ("firmware-sha256", "页面展示固件 SHA256"),
        ("firmware-download", "页面提供同源固件下载"),
        ("Web Serial", "页面说明 Web Serial 安全限制"),
        ("HTTPS", "页面说明网页刷写的安全上下文要求"),
        ("./firmware/releases.json", "读取部署镜像的历史固件版本索引"),
        ('id="fw-version-select"', "刷写页用下拉框选择历史版本"),
        ("selectFirmwareRelease", "支持切换到历史版本回滚"),
        ('id="fw-rollback-ack"', "回滚历史版本前必须显式确认"),
        ('class="swap-page"', "刷写页采用 Swap 单卡模式"),
        ('data-swap-tab="flash"', "刷写页提供刷写 / 回滚切换"),
        ('id="flash-precheck"', "刷写前检查收敛为页内折叠帮助"),
        ('id="flash-success"', "刷写成功合并为页内单张卡片"),
        ('id="flash-destructive"', "一键刷写按钮旁明确清除配置与绑定提示"),
        ('data-prep-retry', "自动下载失败时提供页内重试"),
        ("一键刷写", "刷写主按钮统一为一键刷写"),
        ("web-flash-serial-port.jpg", "刷写页附串口选择真实截图"),
        ('id="ide-dock"', "提供 IDE 式底部常驻面板"),
        ('data-pane="gatt"', "GATT 服务列表作为常驻面板"),
        ('data-pane="nvs"', "开发板 NVS 配置作为常驻面板"),
        ('data-pane="templates"', "模板库合并为常驻面板"),
        ('data-pane="log"', "事件日志作为常驻面板"),
        ('id="ide-status"', "提供 IDE 式底部状态栏"),
        ("toggleIdePane", "侧栏可展开 / 隐藏"),
        ("IDE_KEY", "窗口布局记忆在本浏览器"),
        # ---------- AI Hero 主题层 / 数据信号色 / 移动端引导 ----------
        ("--accent:#f5c451", "主题强调色为 AI Hero 琥珀金"),
        ("--sig-power", "功率使用独立数据信号色"),
        ("--sig-cadence", "踏频使用独立数据信号色"),
        ("--sig-hr", "心率使用独立数据信号色"),
        ('class="hero-value sig-power"', "实时功率读数用功率黄突出"),
        ("function pulseReadout", "真实通知数值变化时读数轻量脉冲"),
        ('id="mobile-guide"', "移动端首页保留功能介绍与刷写提示词入口"),
        ("@media(max-width:899px)", "900px 以下显示移动首页或 Agent 刷写工作区"),
        ("function mgCopyLink", "移动端可复制桌面端链接"),
        ("body.gate-lock .wrap>:not(#connect-gate) .btn.primary", "弹窗时背后主按钮降级，视口内只保留一个实心金按钮"),
        # ---------- 亮 / 暗双主题 ----------
        (':root[data-theme="light"]{', "提供完整亮色主题令牌"),
        ("--page-bg:#e8e3d8", "亮色画框底色对齐暖纸主题"),
        ('class="hero-watermark"', "首页主视觉使用品牌图形水印"),
        ('class="hero-spec"', "首页主视觉提供硬件规格条"),
        ('class="video-meta-bar"', "首页与移动视频区提供元信息条"),
        ('class="strip-head"', "平台条提供结构化标题行"),
        ('class="strip-capabilities"', "平台条区分协议与接口能力"),
        ('class="features-intro"', "功能区采用编辑式引言布局"),
        ('class="feature-num"', "功能卡片提供编号与图标层级"),
        ('04 FEATURES', "功能区元信息使用 FEATURES 而非 MODES"),
        ("--accent-fill:#f5c451", "实心金按钮两种主题都用独立 --accent-fill"),
        ("--on-accent:#0b0b0b", "金色实底上的文字两种主题都保持墨黑"),
        ("--band:#0e0d0c", "暗色提供整幅分段带令牌"),
        ("--band:#f4f0e7", "亮色提供整幅分段带令牌"),
        ("--accent-panel:", "强调面板令牌独立定义"),
        ("--accent-line:", "强调描边令牌独立定义"),
        ("--ring:", "焦点环按主题取色"),
        ('class="home-band home-tasks"', "首页提供任务导航分段"),
        ('class="home-tasks-head"', "任务导航使用编辑式标题区"),
        ("你现在想做什么？", "首页按任务而不是功能组织入口"),
        ('class="home-footer"', "首页提供站点地图页脚"),
        ("function homeOpenBle", "BLE 任务入口先连接再进入目标工具"),
        ("function homeOpenPhoneConfig", "手机配置任务直达手册配网章节"),
        ('bikepower.theme.v1', "主题偏好使用带版本号的 localStorage key"),
        ("prefers-color-scheme: light", "未手动选择时跟随系统主题"),
        ('id="theme-btn"', "桌面顶栏提供主题切换入口"),
        ('id="mg-theme-btn"', "移动端引导页提供主题切换入口"),
        ("function toggleTheme", "点击切换亮 / 暗并持久化"),
        ("function followSystemTheme", "帮助菜单可恢复跟随系统"),
        ('<meta name="color-scheme" content="dark light">', "声明双配色方案，原生控件随主题变化"),
        ('"--md-sys-color-surface":"var(--panel)"', "ESP Web Tools 刷写弹窗随主题取色"),
    ]
    for token, message in required_html_tokens:
        check(token in html, message, failures)
    check(html.count('class="task-row"') == 5, "任务导航提供五个入口", failures)
    check(html.count('class="home-footer-col"') == 4, "首页页脚提供四栏站点地图", failures)
    check(".home-band{background:var(--band)" in experience_css, "首页使用整幅分段带节奏", failures)
    check(".task-row{" in experience_css and ".task-go{" in experience_css, "任务导航行与操作按钮有独立样式", failures)
    check(".home-footer-inner{display:grid" in experience_css, "页脚站点地图使用网格布局", failures)
    check(".feature-grid article{border:0;border-radius:16px;background:var(--panel);box-shadow:var(--surface-shadow-soft)}" in experience_css,
          "功能卡片采用无描边柔和表面而非 1px 描边", failures)
    check("--r-sm:8px" in html and "--r-md:12px" in html and "--r-lg:16px" in html and "--r-xl:20px" in html,
          "圆角收敛为统一令牌阶梯", failures)
    check("font-variant-numeric:tabular-nums lining-nums" in html and "font-variant-numeric:tabular-nums lining-nums" in experience_css,
          "页面统一启用等宽数字", failures)
    check("stroke-width:1.5" in html and "stroke-width:1.7" not in experience_css,
          "UI 线性图标统一 1.5px 线宽", failures)
    # ---------- 网站文案与事实口径 ----------
    check("67 秒" not in html and "67秒" not in html and "67 SEC" not in html,
          "网站文案不再突出演示时长", failures)
    check("固定瓦数" not in html,
          "桥接校正统一使用固定偏移话术", failures)
    check("60 秒恢复失败后模拟" not in html,
          "真实桥接等待状态不再误写为回退模拟", failures)
    check("开发板仅支持一个下游连接" not in html,
          "手册不再误写为仅支持单一下游连接", failures)
    operation_demos = (ROOT / "tools" / "web" / "operation-demos.js").read_text(encoding="utf-8")
    check("连接串口并刷写" not in html and "开始刷写（选择串口）" not in html
          and "开始刷写（选择串口）" not in operation_demos and "下载并准备固件" not in html,
          "手册与演示统一使用一键刷写话术，不再保留手动下载与旧开始按钮", failures)
    check("一键刷写" in operation_demos and "清除配置与绑定" in operation_demos,
          "首页安装演示同步一键刷写与清除数据说明", failures)
    check('data-swap-tab="guide"' not in html and 'id="fg-root"' not in html,
          "移除多步刷写向导入口与旧向导容器", failures)
    # 暗色表面色只允许出现在 :root 令牌里，组件/弹窗必须走变量，否则亮色主题会漏出暗块
    for dark_hex in ("#100f0e", "#171614", "#1e1c19"):
        check(html.count(dark_hex) == 1,
              f"暗色表面色 {dark_hex} 只在主题令牌中定义一次", failures)
    check("--line:rgba(246,241,231,.10)" in html and "--line-soft:rgba(246,241,231,.055)" in html,
          "暗色分隔线改为低对比度透明令牌", failures)
    check("--surface-hairline:" in html and "--surface-shadow:" in html,
          "亮暗主题均提供柔和描边与轻阴影令牌", failures)
    check(".wrap{width:100%;max-width:none;margin:0;border:0;background:var(--bg)}" in experience_css,
          "桌面主面板铺满视口，不再保留两侧画框", failures)
    check(".firmware-prep progress::-webkit-progress-value" in experience_css
          and ".firmware-prep progress::-moz-progress-bar" in experience_css,
          "刷写进度条使用自定义空轨道与主题填充，未下载时不冒充满格", failures)
    check(".compat-context,.compat-permissions,.compat-existing,.compat-handoff" in experience_css,
          "比对页折叠项统一为柔和圆角表面", failures)
    check("document.querySelector(\".masthead\").after(bar)" in device_status_js,
          "遥测条放在顶栏下方独立状态带，不挤占导航", failures)
    check("body.device-status-mobile .telemetry-bar{top:56px;display:grid" in device_status_css,
          "移动设备状态页遥测带独立排列并贴顶栏下方", failures)
    check("rgba(11,11,11,.84)" not in html and "rgba(11,11,11,.86)" not in html,
          "遮罩层随主题取色，不写死暗色", failures)
    check(not re.search(r"acceptAllDevices\s*:\s*true", html),
          "设备选择器不再展示所有无关蓝牙设备", failures)
    check("now-sample.t<=30000" not in html,
          "曲线不再把历史硬裁剪为最近 30 秒", failures)
    cycling_filter = re.search(
        r"const CYCLING_SERVICE_UUIDS\s*=\s*\[(.*?)\];", html, flags=re.S
    )
    cycling_filter_src = cycling_filter.group(1) if cycling_filter else ""
    for service_name in ("cpsService", "hrService", "cscService", "ftmsService"):
        check(service_name in cycling_filter_src,
              f"设备选择器包含 {service_name} 骑行服务过滤条件", failures)
    check("rscService" in cycling_filter_src,
          "RSC 跑步设备可进入兼容性参考列表", failures)

    # ---------- 新手引导（onboarding tour） ----------
    onboarding_tokens = [
        ("bikepower.onboarding.v1", "引导状态使用带版本号的 localStorage key"),
        ("ONBOARDING_VERSION", "集中定义引导版本，便于以后只对新版本展示新步骤"),
        ("function startOnboardingTour", "帮助菜单与手册可重新开始分步导览"),
        ("function endOnboardingTour", "导览支持完成 / 跳过并持久化状态"),
        ("function openFlashPrecheck", "刷写前检查可从帮助菜单直达"),
        ("function autoPrepareSelectedFirmware", "进入刷写页自动预下载并校验固件"),
        ("function showFlashSuccess", "刷写成功后只显示页内成功卡片"),
        ("function resetFlashSuccess", "重新选择版本或再次刷写会重置成功卡片"),
        ("function showObError", "错误恢复给出针对性中文建议而非裸错误码"),
        ("function resetOnboarding", "帮助菜单可重置引导状态（清除 localStorage）"),
        ("id=\"help-btn\"", "顶栏新增帮助入口"),
        ("id=\"help-menu\"", "帮助菜单提供重新开始引导等入口"),
        ("重新开始新手引导", "帮助菜单与手册包含重新进入引导入口"),
        ('id="home-video"', "首页提供居中的使用演示视频区"),
        ('id="mg-video"', "移动端使用说明页提供使用演示视频区"),
        ('data-video-demo', "视频演示使用统一交互容器"),
        ('data-video-status', "视频区提供可访问的加载与缓冲状态节点"),
        ('preload="none"', "视频默认不预加载，避免首屏下载大文件"),
        ('poster="./usage-demo-poster.jpg"', "视频提供同源封面帧"),
        ('src="./usage-demo.mp4"', "视频使用同源 MP4 资源"),
        ('data-src-dark="./usage-demo.mp4"', "视频声明暗色主题资源"),
        ('data-src-light="./usage-demo-light.mp4"', "视频声明亮色主题资源"),
        ('data-poster-dark="./usage-demo-poster.jpg"', "视频声明暗色主题封面"),
        ('data-poster-light="./usage-demo-poster-light.jpg"', "视频声明亮色主题封面"),
        ('data-theme-ready="false"', "视频在主题资源就绪前避免错误封面闪烁"),
        ("--video-poster:url('./usage-demo-poster-light.jpg')", "亮色视频区使用亮色封面"),
        ("--video-chrome-bg:#f4f0e7", "亮色视频元信息条使用暖纸背景"),
        ('data-video-time="8.75"', "视频章节可跳到上电连接"),
        ('class="mg-github"', "移动端页头提供 GitHub 仓库入口"),
        ("function openHomeVideo()", "手册按钮章节可跳转到首页视频演示"),
        ('id="gate-env"', "欢迎卡包含环境检测网格"),
        ('id="gate-env-serial"', "环境检测覆盖 Web Serial"),
        ('id="gate-env-https"', "环境检测覆盖 HTTPS"),
        ('id="cap-btn"', "连接只从右上角胶囊触发"),
        ('data-tour="pill"', "聚光灯锚点：蓝牙连接胶囊"),
        ('data-tour="nav"', "聚光灯锚点：顶部工具导航"),
        ('data-tour="rail"', "聚光灯锚点：左侧设备栏"),
        ('data-tour="stage"', "聚光灯锚点：主区实时数据"),
        ('data-tour="panel"', "聚光灯锚点：底部 GATT/NVS/模板库/日志面板"),
        ('data-tour="flash-target"', "聚光灯锚点：目标固件面板"),
        ('data-tour="help"', "聚光灯锚点：帮助入口"),
        ('data-tour="releases"', "刷写向导锚点：固件版本列表"),
        ('data-tour="flash-start"', "刷写向导锚点：开始刷写按钮"),
        ('data-tour="flash-diagram"', "刷写向导锚点：数据线示意"),
        ("USB JTAG/serial debug unit", "macOS/Windows 串口文案点名正确选项"),
        ("cu.usbmodem", "macOS 串口底层名 cu.usbmodem*"),
        ("cu.usbserial", "CP210x/CH340 板底层名 cu.usbserial-*"),
        ("Bluetooth-Incoming-Port", "明确提示不要选 Mac 蓝牙虚拟串口"),
        ("USB 串行设备", "Windows 串口文案包含 USB 串行设备 (COMx)"),
        ("USB Serial Device", "Windows 串口文案包含英文 USB Serial Device (COMx)"),
        ("Silicon Labs CP210x", "Windows CP210x 板显示对应芯片名"),
        ("USB-SERIAL CH340", "Windows CH340 板显示对应芯片名"),
        ("支持数据传输的 USB 线", "两种系统都提示使用能传数据的 USB 线"),
        ("拔插", "Windows 用拔插前后对比识别新 COM 口"),
        ("设备正在重启", "成功卡片提示设备重启中、等待蓝牙广播"),
        ("window.BikePowerFlash.createSession", "串口生命周期使用独立会话边界"),
        ("./flash-session.js", "加载下载校验与会话互斥模块"),
        ("bikepower-stage-heading", "弹窗阶段标题按主题渲染"),
        ("beforeunload", "活动串口会话提示误关页面风险"),
        ("串口列表里看不到开发板", "错误恢复：看不到串口的针对性建议"),
        ("你选的口不是开发板", "错误恢复：选错串口的针对性建议"),
        ("串口被别的程序占用", "错误恢复：串口占用建议"),
        ("写入中断，固件没有写完", "错误恢复：刷写失败且说明不会变砖"),
        ("showBleFailure", "错误恢复：按证据分类而非统一归因占用"),
        ("还没有 GATT 数据", "空状态即教程：GATT 面板说明连接后会出现什么"),
        ("还没有读取开发板配置", "空状态即教程：NVS 面板说明连接后会出现什么"),
        ("不会用演示值", "实时监控空状态承诺不用演示值冒充设备数据"),
        ("neverShow", "支持“不再显示”并持久化"),
        ("aria-modal", "引导弹窗具备基本 ARIA 支持"),
        ("ArrowRight", "支持左右方向键切换引导步骤"),
    ]
    for token, message in onboarding_tokens:
        check(token in html, message, failures)
    check("listing-share" not in html and "listing-dialog" not in html and "mg-listing-share" not in html,
          "移动端文案生成模块已完全移除", failures)
    check("文案生成" not in html and "生成文案" not in html,
          "页面不再出现文案生成入口或弹窗文案", failures)
    check("bikepower-flash" in agent_prompt and "skills/bikepower-flash/SKILL.md" in agent_prompt,
          "Agent 提示词只指向 bikepower-flash 技能文档", failures)
    check("复制刷写提示词" in html and "复制 Agent 提示词" not in html,
          "按钮文案统一为“复制刷写提示词”", failures)
    check("WorkBuddy、Trae、Codex 系列" in html and "Claude Code" not in html,
          "示例 Agent 按 WorkBuddy、Trae、Codex 系列排序", failures)
    check("复制刷写提示词" in agent_prompt,
          "复制按钮 1.8 秒后恢复为“复制刷写提示词”", failures)
    check("esptool" not in agent_prompt and "SHA256" not in agent_prompt and "0x0" not in agent_prompt,
          "Agent 提示词不内嵌刷写命令细节（由 Skill 承担）", failures)
    check("name: \"bikepower-flash\"" in flash_skill and "esptool" in flash_skill and "verify_flash" in flash_skill
          and "0x0" in flash_skill and "SHA256" in flash_skill,
          "Skill 文档声明 esptool 优先、0x0 全量写入与 SHA256/verify_flash 校验", failures)
    check("浏览器" in flash_skill and "BOOT" in flash_skill and "RST" in flash_skill and "自动扫描串口" in flash_skill,
          "Skill 文档包含自动扫描串口、BOOT/RST 与浏览器兜底", failures)
    check("--dry-run" in flash_skill_script and "verify_flash" in flash_skill_script and "write_flash" in flash_skill_script,
          "Skill 脚本实现 dry-run、write_flash 与 verify_flash", failures)
    check("skills" in site_builder and "copy_flash_skill" in site_builder,
          "站点生成器把 Skill 发布到 Pages", failures)
    check("agent-flash" not in html and "serial-runtime" not in html and "mobile-agent" not in html,
          "复杂 Agent 工作流与 WebUSB 工作区已移除", failures)
    # 不得再出现笼统、无法指导选口的旧文案 / 笼统“USB设备xxx”表述
    check("USB Serial、CP210x、CH34x 或 JTAG/Serial" not in html,
          "删除笼统的串口选择旧文案，改为已核验的精确文案", failures)
    check(not re.search(r"USB设备", html),
          "不出现笼统的“USB设备xxx”串口表述", failures)
    # 导览锚点保留；刷写流程收敛为一键
    check(html.count("target:") >= 7 and all(f'data-tour="{key}"' in html for key in ("pill","nav","flash-target","rail","stage","panel","help")),
          "导览与刷写锚点均已定义", failures)
    check(all(f'kicker:"{label}"' in html for label in ("主连接", "工具导航", "一键刷写", "左侧设备栏", "实时数据", "底部工具窗", "随时回来")),
          "导览覆盖连接 / 导航 / 刷写 / 监控 / 帮助全部主题", failures)
    check("requiresBle:true" in html and "function obTourSteps" in html and 'padStart(2,"0")' in html,
          "导览按蓝牙连接状态自适应增减监控步骤并动态编号", failures)
    check("顶部是 7 个工具" not in html and "6 步界面导览" not in html and "显示欢迎卡" not in html,
          "移除过期导览文案（7 个工具 / 固定 6 步 / 显示欢迎卡）", failures)
    check("按当前界面逐步导览" in html,
          "帮助菜单说明导览随界面自适应", failures)
    check(("刷写前检查" in html and "一键刷写" in html),
          "刷写前检查替代多步向导，一键刷写入主流程", failures)
    check("安装结果以弹窗上方状态为准" not in html and "打开刷写向导" not in html,
          "删除旧重复说明框与旧向导入口", failures)
    dialog_js = (ROOT / "tools" / "web" / "flash-dialog.js").read_text(encoding="utf-8")
    session_js = (ROOT / "tools" / "web" / "flash-session.js").read_text(encoding="utf-8")
    check(all(token in dialog_js for token in ("autoStart", "hideLogs", "setHeading", "bikepower-stage-heading", "刷写失败"))
          and all(token in dialog_js for token in ("正在连接开发板", "正在清除数据", "正在刷写固件", "正在校验并重启")),
          "弹窗适配层支持自动跳过、隐藏串口日志、阶段标题与失败排障", failures)
    check("autoStart: true" in session_js and "prepared.manifest.new_install_prompt_erase = false;" in session_js,
          "会话强制一键自动推进并默认清除设备数据", failures)
    check('"new_install_prompt_erase": False' in site_builder and "BikePower C 通用版" in site_builder,
          "manifest 默认不弹擦除确认且使用精简设备标题", failures)

    check("ThreadingHTTPServer" in server and "tools/web" in server,
          "本地服务脚本从 tools/web 提供页面", failures)
    check("Content-Range" in server and "206" in server and "Accept-Ranges" in server,
          "本地预览服务支持视频 Range 分段与拖动", failures)
    check("function initUsageVideo" in experience_js and "data-video-time" in experience_js,
          "视频播放覆盖层与章节跳转有独立初始化逻辑", failures)
    check("syncTheme" in experience_js and "MutationObserver" in experience_js and "data-theme" in experience_js,
          "视频演示会随网页主题同步切换", failures)
    check("pointerenter" in experience_js and "touchstart" in experience_js and "warm(" in experience_js,
          "视频仅在悬停、触摸或播放意图后按需预热", failures)
    check("is-buffering" in experience_js and ".usage-video-status" in experience_css,
          "视频加载与缓冲状态有独立反馈层", failures)
    check("is-switching" in experience_js and ".usage-video-frame.is-switching .usage-video-play" in experience_css,
          "主题换源期间强制隐藏播放按钮，避免遮挡视频", failures)
    check("syncOverlay" in experience_js and "overlayVisible" in experience_js,
          "播放覆盖层由统一状态函数同步，异常事件顺序不露出黄色按钮", failures)
    check("调功" not in html and "调功" not in experience_js and "调功" not in operation_demos,
          "页面文案不使用“调功”缩写，统一写“调整功率”", failures)
    check("BOOT 按钮" in html and "BOOT 按钮" in operation_demos and "RST" in html and "重启按钮" in html,
          "页面与操作演示明确 BOOT 按钮操作、RST 重启按钮", failures)
    check("自动弹出" in html and "自动弹出" in experience_js and "自动弹出" in operation_demos,
          "热点连接说明先自动弹出配置页，异常时才手动输入地址", failures)
    check("Cache-Control" in server and "no-store" in server,
          "本地服务禁止缓存旧监控页面", failures)
    check("ble-monitor.html" in server and "127.0.0.1" in server,
          "本地服务默认指向 localhost 页面", failures)

    scripts = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
    check(len(scripts) == 1, "监控页包含单个内联脚本，便于静态语法检查", failures)
    for legacy_id in ('id="templates-card"', 'id="compare-templates-card"', 'id="log-panel"', 'id="connect-result"'):
        check(legacy_id not in html, f"旧的页面底部长卡片已并入常驻面板（{legacy_id}）", failures)
    node = shutil.which("node")
    if node and scripts:
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tmp:
            tmp.write(scripts[0])
            tmp_path = tmp.name
        try:
            result = subprocess.run([node, "--check", tmp_path], capture_output=True, text=True, timeout=15)
            check(result.returncode == 0, "监控页内联 JS 语法正确", failures)
            if result.returncode != 0:
                print((result.stderr or result.stdout).strip())
        finally:
            Path(tmp_path).unlink(missing_ok=True)

        runtime_prelude = """
const window = { addEventListener() {} };
const document = {};
const navigator = {};
const customElements = {};
class MutationObserver {}
"""
        runtime_assertions = """
const fixture = {
  schema_ver: 12, device_name: "BikePower-C3", sport_profile: 0, mode: 1,
  power: 260, cadence: 85, has_user_hr: 0, heartrate: 145, power_step: 20,
  power_float: 50, cadence_float: 8, hr_float: 7, broadcast_mask: 7,
  weight: 70, ftp: 250, thr_hr: 175, ride_type: 2,
  custom_wkg_low: 20, custom_wkg_high: 28, custom_pacer_name: "Custom Ride",
  run_speed_x100: 1000, run_pace_float_sec: 12, run_cadence: 170,
  run_cadence_float: 5, run_mode: 1, run_pacer_type: 1,
  run_pace_low_sec: 300, run_pace_high_sec: 420, run_custom_name: "Custom Run",
  led_silent: 0, led_scenes: [
    {mode: 2, color: 2}, {mode: 1, color: 1}, {mode: 3, color: 3},
    {mode: 3, color: 3}, {mode: 4, color: 0},
  ],
};
const merged = {schema_ver: fixture.schema_ver};
fixture.bridge_backup_1_wire=[1,0,0,0,0,0,0,0,0,0];fixture.bridge_backup_2_wire=[1,0,0,0,0,0,0,0,0,0];
const lengths = [];
for (const group of CONFIG_GROUPS) {
  const bytes = encodeConfigGroup(group.key, fixture);
  lengths.push(bytes.length);
  Object.assign(merged, parseConfigGroup(
    group.key, new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
  ));
}
const expectedCore = [1, 4, 1, 85, 0, 1, 145, 0, 0, 50, 8, 7, 20, 0, 7];
const actualCore = Array.from(encodeConfigGroup("core", fixture));
const begin = Array.from(makeConfigBegin(0x01020304, 0x11223344));
const commit = Array.from(makeConfigCommit(0x01020304));
if (!configsEqual(fixture, merged)
    || JSON.stringify(lengths) !== JSON.stringify([15, 22, 24, 12, 14, 16, 10, 10])
    || JSON.stringify(actualCore) !== JSON.stringify(expectedCore)
    || JSON.stringify(begin) !== JSON.stringify([1, 1, 4, 3, 2, 1, 68, 51, 34, 17])
    || JSON.stringify(commit) !== JSON.stringify([2, 4, 3, 2, 1, 31])) {
  throw new Error("BLE 配置网页协议运行时回归失败");
}
const dv = arr => { const u = new Uint8Array(arr); return new DataView(u.buffer); };
const bridgeWire=[1,1,1,1,1,2,3,4,5,6,1,12,0,232,3,2,80,77];
const bridgeBack=parseConfigGroup("bridge",dv(bridgeWire));
if(JSON.stringify(Array.from(encodeConfigGroup("bridge",bridgeBack)))!==JSON.stringify(bridgeWire)
    || makeConfigCommit(1,63)[5]!==63 || bridgeBack.bridge_watts!==12){
  throw new Error("Bridge 原始配置保留及六组提交失败");
}
const editedBridge={...fixture,...bridgeBack,cycling_source:0,bridge_calibration:2,bridge_watts:-25,bridge_percent_x10:1123};
const editedBytes=Array.from(encodeConfigGroup("bridge",editedBridge));
if(editedBytes[1]!==0||editedBytes[10]!==2||dv(editedBytes).getInt16(11,true)!==-25
    ||dv(editedBytes).getInt16(13,true)!==1123
    ||JSON.stringify(editedBytes.slice(2,10))!==JSON.stringify(bridgeWire.slice(2,10))
    ||JSON.stringify(editedBytes.slice(15))!==JSON.stringify(bridgeWire.slice(15))
    ||configsEqual(editedBridge,{...fixture,...bridgeBack})){
  throw new Error("Pages 校正草稿必须编码且保留绑定");
}
if(!validateConfig({...fixture,...bridgeBack,bridge_bound:0}).some(e=>e.id==="cfg-cycling-source")
    ||!validateConfig({...editedBridge,bridge_percent_x10:3001}).some(e=>e.id==="cfg-bridge-percent")
    ||validateConfig({...editedBridge,bridge_percent_x10:3000}).some(e=>e.id==="cfg-bridge-percent")
    ||!validateConfig({...editedBridge,bridge_percent_x10:499}).some(e=>e.id==="cfg-bridge-percent")
    ||!validateConfig({...editedBridge,bridge_watts:-201}).some(e=>e.id==="cfg-bridge-watts")){
  throw new Error("Pages 未绑定及校正边界校验缺失");
}
const upperBridge={...editedBridge,bridge_percent_x10:3000};
const upperBytes=encodeConfigGroup("bridge",upperBridge);
if(upperBytes[13]!==0xb8||upperBytes[14]!==0x0b
    ||parseConfigGroup("bridge",dv(upperBytes)).bridge_percent_x10!==3000){
  throw new Error("+200% 偏移必须保持 3000 的协议倍率往返");
}
const upperEditor=renderBridgeConfig(upperBridge);
if(!upperEditor.includes('value="200.0"')||!upperEditor.includes('max="200"')
    ||!upperEditor.includes('min="-50"')){
  throw new Error("Pages 百分比输入必须显示相对 -50% 到 +200%");
}
const bridgeEditor=renderConfigEditor({configState:{supported:true,current:{...fixture,...bridgeBack},meta:{protocol:1,schema:13,revision:1}}});
const legacyEditor=renderConfigEditor({configState:{supported:true,current:fixture,meta:{protocol:1,schema:12,revision:1}}});
if(!bridgeEditor.includes('id="cfg-cycling-source"')||!bridgeEditor.includes('id="cfg-bridge-percent"')
    ||!bridgeEditor.includes("PM")||legacyEditor.includes('id="cfg-cycling-source"')){
  throw new Error("Pages 桥接表单及旧固件降级失败");
}
const compatCore = Array.from(encodeConfigGroup("core", {...fixture, broadcast_mask: 15}));
if (compatCore.length !== 15 || compatCore[14] !== 15 || compatCore[13] !== 0
    || configsEqual({...fixture, broadcast_mask: 15}, {...fixture})
    || !configsEqual({...fixture, broadcast_mask: 15}, {...fixture, broadcast_mask: 15})) {
  throw new Error("兼容位 0x08 必须随 broadcast_mask 原样编码并参与脏状态比较");
}
if (!validateConfig({...fixture, cadenceWithPower: true, broadcast_mask: 1}).some(e => e.id === "cfg-broadcast-cadence-bundle")
    || !validateConfig({...fixture, cadenceWithPower: true, broadcast_mask: 2}).some(e => e.id === "cfg-broadcast-cadence-bundle")
    || validateConfig({...fixture, cadenceWithPower: true, broadcast_mask: 11}).some(e => e.id === "cfg-broadcast-cadence-bundle")
    || validateConfig({...fixture, cadenceWithPower: false, broadcast_mask: 7}).some(e => e.id === "cfg-broadcast-cadence-bundle")) {
  throw new Error("Pages 兼容位校验必须要求功率+踏频同时启用");
}
const identity = {manufacturer: "萌恩", model: "BP-C3", serial: "", hardware: "v2", firmware: "1.4.0", software: ""};
const idBytes = encodeIdentityProfile(identity);
const idBack = decodeIdentityProfile(new DataView(idBytes.buffer, idBytes.byteOffset, idBytes.byteLength));
if (idBytes[0] !== 1 || idBytes[1] !== 6 || JSON.stringify(idBack) !== JSON.stringify(identity)) {
  throw new Error("设备身份覆盖编解码往返失败");
}
let rejected = false;
try { encodeIdentityProfile({manufacturer: "x".repeat(32)}); } catch (e) { rejected = true; }
if (!rejected) throw new Error("身份覆盖超长字段未被拒绝");
rejected = false;
try { decodeIdentityProfile(dv([2, 1, 0])); } catch (e) { rejected = true; }
if (!rejected) throw new Error("身份覆盖错误版本未被拒绝");
const cps = decodeGattValue("00002a63-0000-1000-8000-00805f9b34fb", dv([0, 0, 0x04, 0x01]));
const hr = decodeGattValue("00002a37-0000-1000-8000-00805f9b34fb", dv([0, 145]));
const bike = decodeGattValue("00002ad2-0000-1000-8000-00805f9b34fb", dv([0x44, 0, 0xe8, 0x03, 0xaa, 0, 0x04, 0x01]));
const status = decodeGattValue("00002ada-0000-1000-8000-00805f9b34fb", dv([0x08, 0xc8, 0]));
const range = decodeGattValue("00002ad8-0000-1000-8000-00805f9b34fb", dv([0, 0, 0xe8, 0x03, 5, 0]));
const name = decodeGattValue("00002a29-0000-1000-8000-00805f9b34fb", dv([0x42, 0x50]));
if (!cps.includes("功率：260 W") || !hr.includes("心率：145 bpm")
    || !bike.includes("功率：260 W") || !bike.includes("踏频：85.0 rpm")
    || !status.includes("目标功率已变更") || !status.includes("200 W")
    || !range.includes("0–1000 W") || !name.includes("BP")) {
  throw new Error("GATT 中文数值解析回归失败: " + [cps, hr, bike, status, range, name].join(" | "));
}
if (gattCharInfo("00002a63-0000-1000-8000-00805f9b34fb").cn !== "骑行功率测量"
    || gattServiceInfo("00001826-0000-1000-8000-00805f9b34fb").cn.indexOf("健身") < 0) {
  throw new Error("GATT 中文描述字典缺失");
}
const svc = (uuid, chars) => ({uuid, characteristics: (chars || []).map(c => ({uuid: c}))});
const boardRec = {info: {manufacturer: "BikePower"}, services: [svc(UUIDS.cpsService), svc(UUIDS.configService, [UUIDS.configMeta, IDENTITY_PROFILE_UUID])]};
const legacyRec = {info: {}, services: [svc(UUIDS.cpsService), svc(UUIDS.configService, [UUIDS.configMeta])]};
const extRec = {info: {manufacturer: "Garmin", model: "Rally", firmware: "3.1"}, services: [svc(UUIDS.cpsService), svc(UUIDS.disService)]};
// 设备名被改成任何值都不影响识别
const renamedExt = Object.assign({device: {name: "BikePower"}}, extRec);
const rb = classifyDeviceRole(boardRec), rl = classifyDeviceRole(legacyRec), re = classifyDeviceRole(renamedExt);
if (rb.role !== "board" || !rb.writable || rl.role !== "board-legacy" || rl.writable
    || re.role !== "external" || re.writable || re.disCount !== 3
    || !supportsIdentityProfile(boardRec) || supportsIdentityProfile(legacyRec) || supportsIdentityProfile(renamedExt)) {
  throw new Error("开发板角色识别回归失败: " + [rb.role, rl.role, re.role, re.disCount].join(","));
}
const routes = [["", "home"], ["#/monitor", "connect"], ["#/compare", "compare"], ["#flash", "flash"], ["#/manual", "manual"], ["#/unknown", "home"]];
for (const [hash, mode] of routes) {
  if (routeFromHash(hash).mode !== mode) throw new Error("路由解析失败: " + hash);
}
if (routeFromHash("#/faq").mode !== "home") throw new Error("已隐藏的 FAQ 路由必须回退首页");
const chRoute = routeFromHash("#ch16");
if (chRoute.mode !== "manual" || chRoute.chapter !== "ch16") throw new Error("手册章节路由解析失败");
if (Object.keys(MANUAL_META).length !== 16) throw new Error("手册目录应为 16 节");
if (linkSnapshot().state !== "unsupported") throw new Error("无 Web Bluetooth 时胶囊应显示不支持");
navigator.bluetooth = {};
if (linkSnapshot().state !== "idle" || linkSnapshot().name !== "连接蓝牙设备") throw new Error("未连接时胶囊应提示连接蓝牙设备");
if (ROLE_SHORT[classifyDeviceRole(boardRec).role] !== "开发板 · 可写入") throw new Error("胶囊角色简称缺失");
const fwBoards = {"generic-c3": {manifest: "firmware/manifest-generic-c3.json", download: "firmware/a.bin"}};
const fwIndex = {schema_version: 1, releases: [
  {tag: "v4.2.0", latest: true, boards: fwBoards},
  {tag: "v4.1.3", latest: false, boards: {}},
  {tag: "v4.1.1", latest: false, boards: {"generic-c3": {manifest: "firmware/v4.1.1/manifest-generic-c3.json", download: "firmware/v4.1.1/a.bin"}}},
]};
const fwList = normalizeFirmwareReleases(fwIndex, null);
if (fwList.length !== 2 || fwList[0].tag !== "v4.2.0" || fwList[1].tag !== "v4.1.1") throw new Error("历史版本索引应丢弃无板型的版本");
const fwFallback = normalizeFirmwareReleases(null, {available: true, tag: "v4.2.0", version: "4.2.0", boards: fwBoards});
if (fwFallback.length !== 1 || !fwFallback[0].latest) throw new Error("缺少 releases.json 时应退回 latest.json 单版本");
if (normalizeFirmwareReleases({schema_version: 2, releases: fwIndex.releases}, null).length !== 0) throw new Error("未知索引版本不应被信任");
if (safeSitePath("firmware/v4.1.1/manifest-generic-c3.json") !== "./firmware/v4.1.1/manifest-generic-c3.json") throw new Error("历史版本 manifest 路径应被允许");
if (safeSitePath("firmware/../x") !== null) throw new Error("路径穿越必须被拒绝");
"""
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tmp:
            tmp.write("const BikePowerConnectionHelp = require(" + json.dumps(str(ROOT / "tools/web/ble-connection-help.js")) + ");\n")
            tmp.write(runtime_prelude)
            tmp.write(scripts[0])
            tmp.write(runtime_assertions)
            runtime_path = tmp.name
        try:
            result = subprocess.run([node, runtime_path], capture_output=True, text=True, timeout=15)
            check(result.returncode == 0, "网页六组小端编码、桥接编辑和旧固件兼容正确", failures)
            if result.returncode != 0:
                print((result.stderr or result.stdout).strip())
        finally:
            Path(runtime_path).unlink(missing_ok=True)
    else:
        check(False, "未找到 node，无法检查监控页内联 JS 语法", failures)

    check("tests/check_ble_monitor.py" in quality_gate,
          "quality_gate.py 聚合 BLE 监控静态门禁", failures)
    check("tests/test_prepare_web_flash_site.py" in quality_gate,
          "quality_gate.py 聚合刷写站点生成回归", failures)
    check("SHA256" in site_builder and '"ESP32-C3"' in site_builder and '"offset": 0' in site_builder,
          "站点生成器校验摘要并生成 ESP32-C3 0x0 manifest", failures)
    check("ReleaseUnavailable" in site_builder and '"available": False' in site_builder,
          "没有 Release 时站点生成器降级为禁用刷写", failures)
    for action in (
        "actions/checkout@v7",
        "actions/setup-python@v7",
        "actions/configure-pages@v6",
        "actions/upload-pages-artifact@v5",
        "actions/deploy-pages@v5",
    ):
        check(action in pages_workflow, f"Pages 工作流使用 {action}", failures)
    check("pages: write" in pages_workflow and "id-token: write" in pages_workflow,
          "Pages 工作流声明部署所需最小写权限", failures)
    check("device-status-mobile.html" not in pages_workflow,
          "Pages 工作流不再发布内部设备状态原型", failures)
    check("serve_ble_monitor.py" in tests_readme and "ble-monitor.html" in tests_readme,
          "tests/README.md 记录 BLE 监控客户端用法", failures)

    if failures:
        print(f"{TAG} 结果: {len(failures)} 失败")
        return 1
    print(f"{TAG} PASS: BLE 监控客户端门禁通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
