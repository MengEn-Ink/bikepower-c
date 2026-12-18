# 测试脚本使用说明

## 自动工程前置与配置边界

- `python3 scripts/tools/test_doctor.py --json`：只读检查 Python/Node 依赖、各自 Chromium、编译器与 OpenSSL 编译链接；缺失/超时非零，不自动安装。macOS 可对该命令设置 `CPATH`/`LIBRARY_PATH` 指向已安装的 OpenSSL。
- `tests/test_process_runtime.py` 验证本进程 SIGTERM 前置及有界回收；强制 kill 保留失败，不能证明状态落盘。实际虚拟 E2E/GDB 入口共用此规则。
- `tests/test_json_import.py` 编译实际纯 C 源码并用 ASan/UBSan 检查 token、溢出、重复键、嵌套作用域、深度、缩窄、截断和固定种子输入；受限契约见[技术参考](../docs/dev/01-technical-reference.md)。
- `virtual_board_coredump.py --help` 是隔离候选故障注入入口，重定向虚拟 PC 到 abort；runtime Flash/dump 保持私有，FAIL 不代表实体缺陷或保证取证。生产 defaults 未随实验改变。

## Pages 刷写稳定性

- `node --test tests/test_web_flash_session.cjs tests/test_web_flash_vendor.cjs`：准备取消、下载超时、串口迟到返回与清理失败保护、刷新记录、锁定同源快照逐字节及依赖闭包。
- `node tests/test_web_flash_browser.cjs`：真实10.4.0组件，下载中刷新、窄窗实际ew-dialog可见、显式安装、失败清理与无自动续写；串口为替身，不证明实体刷写成功。
- 同源模块由站点copytree一并分发，固件版本/写入范围不变；结果与未验项见[刷写稳定性](../docs/dev/67-pages-flash-stability.md)。

## Pages 连接异常恢复指引

- `node --test tests/test_ble_connection_help.cjs`：15类分类、选择阶段隔离、已知绑定/通用建链区分、Mac/Windows定向步骤、原始错误保留。
- `node tests/test_ble_connection_help_browser.cjs`：双主题900/1440宽、连接门/侧栏步骤、原始错误转义、手册父章节保留与导航、横向溢出。接入 `tests/web-flash` 的 test/browser 脚本。
- `BP_BROWSER_CHANNEL=chrome` 可运行现有独立Chrome；测试用BLE替身，不访问真实设备，不清系统配对。Python与Node Playwright各安装匹配的Chromium，不能仅装Node浏览器覆盖Python回归。
- 分类与实际Mac恢复证据边界见[Pages恢复说明](../docs/dev/66-pages-connection-recovery.md)。

## 核心重复测试 harness

- `python3 tests/core_suite.py --layer host --repeat 2 --report-dir tests/reports/core-host`：固定用例登记、依赖前置、argv 直传、每轮独立日志、失败不被后续 PASS 覆盖；报告目录不可复用，避免覆盖原失败；`--case transport` 可单跑，`--layer browser|all` 加入生产门户浏览器回归。浏览器需匹配的 Playwright 和 Chromium，Windows 可用 `SYSTEM_CHROME` 显式指向独立无头 Chrome。
- `python3 tests/core_device_e2e.py --address <BLE地址> --port <串口> --board generic-c3 --name <设备名> --out tests/reports/core-device.json`：默认五轮 × 60 秒，模拟骑行掩码 15/7 交替，逐轮重新发现和连接、八组读回、CPS/HRS 数值/踏频/停更及 FTMS 控制/ERG 校验；`finally` 恢复原八组并 ROM 重启回读。原配置、绑定不清除，不自动配对；FTMS 控制要求事先完成正常系统配对。
- 设备 E2E 启动前检查 `bleak/pyserial/esptool`（Windows 另需 WinRT）；默认控制模式只读检查系统配对，未配对在连接/写配置/复位前 FAIL。已配对仅是前置条件，不等价加密控制 PASS；不自动接受配对、不清绑定。
- 设备报告与 `<报告名>-original-private.json` 均拒绝覆盖；每次换新报告名。快照包含 DIS 串号，可供 `--original` 身份校验使用；私有文件不上传。
- `--data-only` 仅验证非零功率、CPS 曲柄踏频、HRS 与重连。报告保留 `control_status=NOT_RUN`、`full_acceptance=false`，不能替代控制或目标 App 验收；同一 Windows 中心端的多路订阅不等于两个独立下游。
- `--original <本轮原快照.json>` 支持异常收尾时恢复独立完整八组，必须带匹配的 DIS 序列号；私有快照不上传。`--firmware <app.bin>` 仅记录期望 SHA256，不冒称已读回镜像；`--expected-git <短提交>` 可拒绝不匹配的板端遥测身份，烧录校验仍须独立执行。
- `core_harness.DeviceLease` 仅协调遵守此锁的本机 harness；不控制第三方 App、旧脚本或其他电脑。串口/BLE 写入仍须统一执行者。核心数据面、离线断言、真实 NimBLE 虚拟板、系统缓存和目标 App 分层报告，不互相代替。
- `test_core_harness.py`、`test_core_device_e2e.py` 及五宽度输入聚焦回归已接 quick/full 与质量门禁。旧 `ble_release_control_soak.py` 补齐真实 ERG 最后五帧、精确 3 字节控制响应、取消/恢复/释放错误；旧假帧夹具仍仅证明编排分支，不证明无线协议。

## 本地虚拟开发板

- Windows：`./scripts/virtual_board.ps1 setup`、`doctor`、`build`、`test -Security -Running`、`debug`；构建在 Windows，仿真在同机 WSL2，不访问真实串口/蓝牙。
- macOS Apple Silicon/Linux：`sh scripts/virtual_board.sh setup|doctor|build`，`test build/virtual-board-build --security --running`，`debug build/virtual-board-build --gdb riscv32-esp-elf-gdb`。macOS Apple Silicon 已有实际 C3/NimBLE 与 GDB 软件证据，Intel 无固定版原生包；不替代实物验收。
- `tests/test_virtual_observation.py`：设备uptime观察窗/宿主deadline分离，停钟、回退、重启、挂起、取消与帧数不足12项负例。`virtual_board_multi_client.py --expected-git <镜像短SHA>` 默认观察60秒设备时间，要求至少80%逐路帧数，另观察75秒设备时间验证上游掉线恢复；宿主deadline有界。报告绑定bin/ELF与时钟口径，不改实际固件通知频率，不把虚拟结果当射频/WiFi证明。
- `tests/test_virtual_board.py` 验证 LTK/未知命令拒绝；`virtual_board_e2e.py` 跑实际 NimBLE/配置/通知/重启/恢复；`virtual_board_gdb.py` 验证符号断点、栈与单步。
- `--inject-failure after-config|cancel-after-config` 仅针对私有虚拟镜像，预期整体 FAIL/非零且原配置恢复与 reset 回读通过，不是正常 E2E PASS。
- CI 运行独立 `virtual-board` job，只上传公开报告/GDB日志，不上传 keys/Flash 私有副本。虚拟刷写目前精确覆盖4 KiB，真实缓存/射频/发行门禁保持，详见[运行与边界](../docs/dev/48-local-virtual-board.md)。

## BINAVI连接修复与上线前验证

- `python3 tests/test_ble_connection_recovery.py`：生产函数Host确认、状态26、真实失败、早到订阅、幂等确认及异句柄隔离；已接入quick/full、质量门禁和双板构建前测试。
- `python3 tests/ble_config_e2e.py --port <串口> --board generic-c3 --address <目标BLE地址> --reset-method rom`：禁缓存八组事务、Meta前后稳定核验、重启持久化和原配置恢复；ROM方式用当前解释器调用esptool，不烧录。取消异常也必须完成原配置恢复；WinRT重连建议`--scan-timeout 30 --settle-seconds 8`，失败仍保留而非自动假绿。
- `python3 tests/stage3_conn_test.py --address <目标BLE地址> --no-serial --hold-sec 8`：两次独立精确扫描、连接、断开；无串口参数时不得冒充串口状态验证。
- `python3 tests/test_ble_e2e_transport.py`：离线验证精确目标不回退、缓存参数、复位及Meta fence；真实BLE端到端仍须另跑。
- 正式发布仍需最终提交/版本绑定、双板固件及全部P0证据；当前准备不自动提交/发布，不把BINAVI首次分类、多角色、详情/校准列为已解决。

## 骑行端适配采集回归

- `node tests/test_pages_capture_browser.cjs`：实际Pages两侧只读采集、默认逐台、双连失败保留、稳定标识、刷新、单側导入导出与差异展示，外部BLE为替身，采样等待加速；已接入浏览器入口。
- `node --test tests/test_ble_compatibility.cjs`：23項模型回归，包括双向差异与未知权限。
- 实际双BLE连接及目标App仍待实物验收，见 [采集记录](../docs/dev/42-cycling-compatibility-capture.md)。

## Pages 全站布局回归

- `node tests/test_pages_layout_browser.cjs`：浅深主题 × 900/1280/1600 px，七个原路由、三分区导航、激活态、菜单关闭/键盘焦点、首页内容顺序、顶栏文字与横向溢出；已接入 `npm run browser --prefix tests/web-flash`。
- `node tests/test_pages_video_browser.cjs`：真实 Range 分段下验证首屏不请求视频、悬停/触摸按需预热、播放、缓冲提示、播放中切换主题保留进度、章节跳转与移动端播放；已接入 `npm run browser --prefix tests/web-flash`。
- `node tests/test_agent_prompt_browser.cjs`：桌面与移动端按钮文案为“复制刷写提示词”，校验复制内容只包含 `bikepower-flash` Skill 名称与公开 SKILL.md 地址，非默认版本/板型才追加提示，不内嵌 esptool、SHA256、0x0 或固件地址；已接入 `npm run browser --prefix tests/web-flash`。
- `python3 tests/test_bikepower_flash_skill.py`：`bikepower-flash` Skill 与 `scripts/flash.py` 离线回归，覆盖自动扫描串口、多串口选择 ESP32-C3、460800→115200 降速、串口占用/无口/错芯片、SHA256 失败阻断、写入重试一次、verify_flash 校验失败、回滚确认与 `--dry-run`/`--json`；已接入 quick 操作门禁与质量门禁。
- 可用 `BIKEPOWER_CHROMIUM_PATH` 显式指定现有 Chromium 可执行文件；未指定时沿用 Playwright 默认。只启动独立无头测试，不读取用户浏览器资料，不触发真实蓝牙或串口请求。
- 本轮变化及实物/Safari 未覆盖边界见 [布局更新记录](../docs/dev/41-pages-layout-refresh.md)。

## 协议及 Pages 审查修复回归

- `python3 tests/test_audit_regressions.py`：生产 CPS 扩展与截断、uint64 累计/饱和/暂停/Reset、同脚步幅和 FTMS 完整记录。
- `python3 tests/test_control_delivery.py`：实际控制点、CCCD 发送守卫及主循环 mailbox；忙拒绝、应用后确认、失效票据、RSC uint32 dm 与精度。
- `node tests/test_pages_audit_browser.cjs`：CSC 轮+曲柄/回绕、FTMS 连续更新、来源新鲜度、截断不污染、八组完整读取与 revision fence。
- 桥接 DOM 及上述浏览器回归已接 `npm run browser --prefix tests/web-flash`、Pages 异常回归入口、quick/full 与严格质量门禁。
- `python3 scripts/tools/quality_gate.py --build-dir build-review --strict`：独立候选目录构建，并用当前解释器运行专项，避免旧 CMake defaults 或 Python 环境漂移。
- 真实桥接关闭 FTMS，模拟骑行保留 FTMS；本轮仅宿主和浏览器替身，不证明配对、物理 flash、真实 App 或认证通过。

## 持久化稳定性加固

- `python3 tests/test_persistent_store.py`：ASan/UBSan 编译生产快照/NVS/身份模块；immediate-write 替身覆盖失败、截断、回读损坏、模拟掉电、重启、旧键迁移、代次回绕和 1000 次保存重载。
- `python3 scripts/tools/quality_gate.py --no-build --strict`：完整离线门禁，依赖缺失与专项跳过计失败；每个专项有 180 秒超时。ESP-IDF 构建需另外执行或去掉 `--no-build`。
- host Makefile 将领域头文件加入所有目标依赖，避免仅改头文件后增量测试沿用旧二进制。
- 当前修改未烧录；仿真故障不替代实际 flash 断电与长时间 WiFi/BLE 共存验收，详见 [持久化加固](../docs/dev/38-persistence-stability-hardening.md)。

## 本轮审查新增回归

- `make -C test run`：补充四种预设 × 两种跑步模式保存后用户步频保持、三种名称字段非法输入不污染输出，以及 Unicode/代理对还原。
- `python3 tests/test_mock_server_shutdown.py`：验证继承 SIGTERM 忽略状态及屏蔽掩码时仍可正常退出；mock 显式注册 SIGTERM，并在 POSIX 恢复信号掩码，异步 shutdown 避免主线程死锁。已接入总质量门禁。
- 离线回归不证明真实 flash 多键原子性；残余风险和当前验证见 [项目审查](../docs/dev/37-project-review-and-optimization.md)。

## 设备状态遥测

离线回归：`python3 tests/test_device_telemetry.py` 和 `node tests/test_device_telemetry.cjs`；浏览器回归 `node tests/test_device_status_browser.cjs` 使用受控协议输入，不构成实物验收。实际设备刷入候选后执行 `python3 tests/ble_telemetry_e2e.py --seconds 30 --report tests/reports/telemetry-device.json`，验证四组通知、CPU、RSSI、堆门限、退订与两次连接；测试前释放网页和 App。协议与验收边界见 [遥测验证](../docs/dev/36-device-telemetry-verification.md)。

## BLE 标准服务与兼容诊断

- `python3 tests/test_ble_compatibility.py`：生产双 profile GATT 回调 ASan/UBSan、15 项快照/规则/报告校验及实际 Pages 浏览器回归，已接入总质量门禁。
- `python3 tests/test_ble_standard_contract.py`：生产 FTMS 固定 Feature/范围、控制点容量与事务、状态通知、GAP 生命周期、跨特征 indication FIFO 的预留/确认/失败/旧 token 隔离，以及跑步 7 种通知掩码 ASan/UBSan；广播覆盖双模式 × 7 掩码 × 3 名称，校验 31 字节与 UTF-8 边界。
- 页面回归覆盖快照固定、读失败和权限未知、报告导入导出、注入防护、双主题对比度、全部标签连接释放、在途 GATT、刷新暂停及场景改变后实测失效。
- `python3 tests/ble_selftest.py --profile cycling`：实际读取 CPS Feature `08001000`、Sensor Location `05`、CSC Feature `0200`（仅曲柄踏频）、FTMS 目标范围及标准属性。跑步使用 `--profile running --control` 验证目标速度与暂停/恢复；控制前必须订阅并 Request Control，Stop/Pause 需携带控制信息。
- 私有广播、目标端握手、骑鬥与码表连续连接及长期数据稳定仍需原生采集和目标实测，未执行时记录 `NOT_RUN`。

实现与本轮证据见 [BLE 兼容性诊断](../docs/dev/32-ble-compatibility-diagnosis.md)。

## 三设备桥接主备回归

- `make -C test run`：领域层、三设备 wire、0W 校正与纯 C 主备状态机。
- `python3 tests/test_bridge_session.py`：ASan/UBSan 执行生产会话、扫描及 `bridge_runtime`；覆盖单设备终态、最近成功优先、两轮降级、低频恢复、手动暂停与临时测试。
- `python3 tests/check_bridge_failover_contract.py`：主任务接线、Portal mailbox 与自动路径不扫描契约，已接入 quick/full 和质量门禁。
- `python3 tests/portal_bridge_browser.py --screenshot-dir <目录>`：生产压缩页面的三设备列表、首选/删除/满容量替换、实际来源、模拟降级及 0W 预览。
- `python3 tests/ble_config_e2e.py --port <串口> --board <板型>`：八组配置事务、NVS 重启持久化与完整原配置恢复；离线帧回归使用 `tests/test_ble_config_e2e.py`。

离线替身不能证明真实主备接管、重启自动连接、真实 0W 或无线共存。
历史结果见 [清理验证报告](../docs/archive/30-local-cleanup-verification-report.md)，本轮结果见 [仓库治理报告](../docs/dev/31-repository-hygiene-report.md)，实物条件不具备时明确 `NOT_RUN`。

## 稳定性异常端到端回归

- `python3 tests/portal_exception_browser.py`：实际压缩页面在 320/390/1440 宽度验证读取失败/非法 JSON、轮询断网恢复、外部 revision、保存失败重试、成功响应丢失、重复点击、异事务等待超时、扫描取消及关闭失败重试。
- `python3 tests/test_pages_exceptions.py`：Node Playwright 执行生产表单、编码和实际 BLE 响应匹配；13 类事务场景覆盖订阅失败、BEGIN/组/COMMIT 拒绝与传输失败、BEGIN 丢响应、异事务/异 opcode、损坏响应、超时、断连、CANCEL 失败及恢复重试，断言监听器释放与零未处理异常。
- `python3 tests/test_portal_faults.py`：ASan/UBSan 执行生产 HTTP 接收→提交→主任务回调→runtime；覆盖请求缓冲分配失败、非法/超长/截断/分段/超时输入、小数及过期 revision、忙拒收、串事务、保存失败与重试、关闭和缺失 applied 的成功结果。
- `python3 tests/test_device_gate_commands.py`：双板/双 profile 设备门禁命令契约，确保显式板型传给直接自测；双板构建后不从根 sdkconfig 错猜设备。

前两个入口已加入 quick/full 操作门禁；生产 cJSON 故障回归加入 full 与完整质量门禁。
浏览器需要 Python Playwright、`tests/web-flash` 的 Node 依赖与 Chromium；
安装参考 `.github/workflows/ci.yml`。cJSON 回归使用本地 ESP-IDF 源码。
传输和 NVS 结果注入不能替代真实热点、flash 写失败、真实功率计和手机原生授权验收。
历史验证见 [异常报告](../docs/archive/28-stability-exception-test-report.md)，执行计划已 [归档](../docs/archive/16-stability-exception-test-plan.md)。
设备验证前复用构建目录时须显式 `idf.py ... reconfigure build`，核对日志中的
`BIKEPOWER_GIT_SHA` 和实际镜像 SHA256；CMake 缓存的旧 Git 标识不能作为当前镜像身份。

## 自动优化新增验证

- `python3 tests/test_ble_config_service.py`：ASan/UBSan 执行生产八组配置 GATT 回调，覆盖提交拒收、重复 BEGIN、revision 和断连取消。
- `python3 tests/test_ble_runtime.py`：编译生产快照发布/采集/打包函数，验证模拟、桥接、跑步同轮字段一致。
- `python3 tests/test_portal_runtime.py`：使用本地 ESP-IDF cJSON 执行生产门户 handler，验证最长转义、超限 JSON、300 秒续期、done 重试/代次与重启取清；替身不能证明无线共存。
- `python3 tests/test_maintenance_tools.py`：门禁参数、源码事实漂移、Markdown 标题/重复标题/引用链接/代码块边界。
- `python3 scripts/tools/quality_gate.py --level docs`：纯文档门禁；`--no-build` 保留 host/专项验证并明确跳过构建。默认完整门禁仍包含构建。
- `python3 scripts/tools/doc_facts.py --write`：生成源码事实摘要；`python3 scripts/tools/check_markdown_links.py` 校验链接与锚点。

生产门户 cJSON 回归需要本地 ESP-IDF 源码，放在 full 操作门禁与完整质量门禁；
quick 保持无 ESP-IDF 依赖。宿主机 C11 编译显式启用 `_POSIX_C_SOURCE=200809L`。

## 核心门户与桥接新增验证

- `node tests/test_pages_bridge_browser.cjs`：Pages 浅暗主题真实 DOM 编辑、八组校正保存、绑定保留、未绑定保护、旧固件五组降级、手机引导与键盘焦点；BLE 事务响应为替身，不能代替真机验收。

- `python3 tests/test_bridge_session.py`：ASan/UBSan 执行生产会话与扫描代码，覆盖 CCCD、DIS、代次、两样本、过期、重连和取消。
- `python3 tests/check_portal_render.py`：生产压缩页面在 320/390/1440 宽度验证保存失败、桥接、0W、过期、身份复制、心率、跑步和关闭 WiFi。
- `python3 tests/cps_peripheral_fixture.py --control /tmp/bikepower-cps-control.json --duration 600`：macOS 独立 CPS 上游，控制文件指定 `power` 和 `pause`。macOS 不允许注册自定义 DIS，不能替代真实功率计身份测试。
- `python3 tests/bridge_device_e2e.py --device <macOS-BLE-UUID> --control /tmp/bikepower-cps-control.json`：已连接设备热点时，验证双 BLE + WiFi、校正、0W、过期、重连及堆，finally 恢复原模拟配置。

> BikePower C 设备测试脚本集合
> 更新日期：2026-11-04（v4.2.1：核心门户、真实功率桥接与自动优化门禁）

---

## 〇、目录分工说明

项目根下有两个测试目录，**职责不同、不合并**（评估结论见文末「test/ 与 tests/ 合并评估」）：

| 目录 | 用途 | 内容 |
|------|------|------|
| `test/` | 领域层 host 单测（纯 C） | `test_domain.c` + `Makefile`，产物 `test/test_domain` 已 gitignore |
| `tests/` | 设备测试 + 静态门禁 + mock + 工具（本目录） | Python / Shell 脚本 |

`test/` 由 ESP-IDF 生态约定保留给 host 单测；`tests/` 放所有需要外部依赖（Python/bleak/pyserial/Node）的脚本。

---

## 一、环境依赖

### 系统要求

| 项目 | 要求 |
|------|------|
| 操作系统 | Linux（已验证 Ubuntu） |
| Python | 3.8+ |
| Node.js | 16+（仅 `check_portal_js.py` 需要） |
| 串口权限 | 当前用户在 `dialout` 组（访问 /dev/ttyACM0） |
| 网络工具 | `nmcli`（仅动态配网测试需要切换 WiFi 时用） |
| 无线网卡 | 支持 AP 模式连接的 WiFi 网卡（如 wlp1s0） |

### Python 依赖

```bash
python3 -m pip install -r requirements-test.txt
```

| 包 | 用途 | 脚本 |
|----|------|------|
| `pyserial` | 串口通信（设备重启、日志抓取） | serial_capture.py, serial_daemon.py |
| `bleak` | BLE 五服务自测 | ble_selftest.py, stage3_conn_test.py |
| `fitparse` | 读取真实骑行 FIT 并复验统计基准 | analyze_fit_reference.py |

### ESP-IDF 工具链（编译固件时需要）

```bash
# 已安装 ESP-IDF v5.5.4，导出环境
export IDF_PATH=/home/mengen1014/work/esp32-power/esp-idf
source $IDF_PATH/export.sh
```

---

## 二、脚本分类清单（按用途）

### A. 静态门禁（无需设备，CI 前置）

每次代码改动必跑的前置门，全部静态扫描源码，零设备依赖。

| 脚本 | 用途 | 规则 ID | 优先级 |
|------|------|---------|--------|
| `check_portal_js.py` | 门户 JS 语法静态检查（`main/web/app.js` 跑 `node --check`） | TC-3a | **最高，每次改动必跑** |
| `check_portal_structure.py` | 门户结构静态检查（路由表 / HTML / 占位符 / API 一致性） | TC-3d | 高 |
| `test_portal_theme_browser.cjs` | 双主题持久化、四宽布局、对比度与草稿隔离 | 浏览器 | 高 |
| `test_portal_intensity_browser.cjs` | 固定顶部三参数、滑杆拖动/键盘/触屏、整数功率、FTP 图示、无效输入、摘要展开、保存忙态/失败草稿、会话关闭与恢复；可用 `--screenshots <目录>` 保存双主题四宽截图 | 浏览器 | 高 |
| `test_portal_inputs_browser.cjs` | 首次核心数值与折叠、展开不保存与保留草稿，已有机器人/跑步/功率计/固定心率恢复；模式等宽居中、五项组合栏与全宽滑杆、配速保存换算、44px 触控、同步、非法输入、忙态/失败/结束禁用、主题与扫描焦点；`--screenshots <目录>` 输出初始页及双主题四宽截图 | 浏览器 | 高 |
| `test_portal_recovery_browser.cjs` | 隐藏错误聚焦、模式保留、最新已应用配置恢复、保存失败草稿、临时功率计取消及 503 保留、忙态/结束禁用、双主题四宽；接入 quality、operation 与 Pages 浏览器门禁 | 浏览器/mock | 高 |
| `check_config_consistency.py` | 常量一致性静态检查（config 头文件 ↔ 引用方） | TC-3c | 高 |
| `check_nvs_schema.py` | NVS schema 静态一致性检查（nvs_store ↔ config） | TC-3e | 高 |
| `check_board_desc.py` | 板型描述表静态一致性检查（board_detect ↔ config ↔ Kconfig） | TC-3f | 高 |
| `check_tasks_wdt.py` | 任务/队列/WDT 静态完整性检查（每个 xTaskCreate 后必须有错误检查） | TC-3g | 高 |
| `check_operation_coverage.py` | 操作覆盖矩阵检查（关键操作必须绑定自动化或人工门禁） | TC-3j | 高 |
| `check_ble_advertising_fields.py` | BLE 广播字段检查（骑行/跑步服务 UUID 与名字预算） | TC-BLE-ADV | 高 |
| `check_ftms_control_contract.py` | FTMS 控制点参数校验、应用接纳与 Result Code 静态契约 | TC-BLE-CP | 高 |
| `check_wifi_done_contract.py` | WiFi 配网完成通知、pending latch 与幂等清理静态契约 | TC-WIFI-DONE | 高 |
| `test_prepare_web_flash_site.py` | Pages 双板固件选择、SHA256、manifest、历史版本镜像（回滚）、降级和路径安全回归 | TC-WEB-FLASH | 高 |

```bash
# 一键跑全部静态门禁
for s in check_portal_js check_portal_structure check_config_consistency \
         check_nvs_schema check_board_desc check_tasks_wdt check_operation_coverage \
         check_ble_advertising_fields check_ftms_control_contract \
         check_wifi_done_contract; do
    python3 tests/$s.py || exit 1
done
python3 tests/test_prepare_web_flash_site.py
```

### A.1 协议与 harness 离线回归（无需设备）

| 脚本 | 用途 |
|------|------|
| `test_ble_protocol_vectors.py` | 用独立 JSON golden vectors 同时校验生产 C encoder 与无 bleak Python parser |
| `test_ble_reconnect_harness.py` | 用 fake scanner/client 断言两轮连接必须各自重新扫描并显式断开 |
| `test_ble_running_harness.py` | 离线验证逐 opcode indication 等待、严格增长/冻结 helper 与 moving/pause/reset/resume 四阶段结构 |
| `test_device_profile_harness.py` | 用 fake HTTP/runner 断言测试阶段强制 mask=7、running `--control` 参数和 `finally` 恢复原配置 |
| `device_profile_harness.py` | 真机 profile 编排器；临时切换 cycling/running 并强制全广播、调用 selftest，最后恢复原 profile/mask 和完整 running 持久配置 |
| `analyze_fit_reference.py` | 提取真实 FIT 的 1Hz 功率/踏频/心率统计，并与固定 SHA-256 基准复验 |

```bash
python3 tests/test_ble_protocol_vectors.py
python3 tests/test_ble_reconnect_harness.py
python3 tests/test_ble_running_harness.py
python3 tests/test_device_profile_harness.py
python3 tests/check_ftms_control_contract.py
python3 tests/check_wifi_done_contract.py
python3 tests/analyze_fit_reference.py /path/to/ride.fit \
  --verify tests/fixtures/ride_reference_metrics.json
```

这些检查证明编码、解析与编排契约在 host 上成立，不等于 NimBLE GATT、断开重广播或标准客户端已经通过真机验收。

领域层 `test/test_domain.c` 还会运行固定/16 种子 90 分钟统计回归、24 小时等效快照、极值/退化区间、ERG 高频目标、心率锁定切换，以及 1Hz 通知抖动、丢样和重复保持仿真。FIT 文件不提交到仓库；`tests/fixtures/ride_reference_metrics.json` 只保存统计摘要和附件 SHA-256。附件不匹配时 `--verify` 会失败，避免误用其他骑行记录更新基准。

### B. 设备端动态自测（需真机 + 串口/BLE）

| 脚本 | 用途 | 依赖 | 触发方式 |
|------|------|------|----------|
| `ble_selftest.py` | 按 cycling/running profile 验证互斥 GATT 服务、通知 payload 与 FTMS 控制点；running `--control` 逐 opcode 等待 indication 并分四阶段检查会话 | bleak | 设备启动后直接跑 |
| `device_profile_harness.py` | 通过配网页 API 临时切换 profile，测试时强制 `broadcast_mask=7`，并在 finally 恢复原配置 | bleak + 设备配网态 HTTP | 设备处于配网态时跑 |
| `ble_broadcast_monitor.py` | 通过配网页 API 切换广播项，并验证 CPS/HRS/CSC/FTMS 通知是否按开关停止/恢复 | bleak + 设备配网态 HTTP | 设备进入配网态后跑 |
| `stage3_conn_test.py` | 两轮独立扫描 → 连接 → 显式断开，验证每次断开后恢复广播 | bleak，可选 pyserial | 设备启动后直接跑 |
| `stage5_portal_test.py` | 配网门户 HTTP 路由自测（/api/xxx JSON 接口） | Python3 | 设备进入配网态后跑 |
| `../scripts/tools/serve_ble_monitor.py` + `../tools/web/ble-monitor.html` | 本地浏览器 BLE 监控与配置编辑器：保留会话曲线，读取/修改全部持久配置，显示事务保存结果，并记录断连、通知停更和数值异常 | Chrome/Edge Web Bluetooth | 启动本地服务后浏览器手动授权连接 |

### C. 本地 Mock（无需烧设备调试前端）

| 脚本 | 用途 | 端口 |
|------|------|------|
| `mock_server.py` | 复刻设备全部 /api/xxx JSON 接口 + 首页静态资源，本地调试 `main/web/` 前端 | 默认 8080 |
| `test_portal_config_save.py` | 自动启动 mock server，模拟网页端 POST `/api/config` 保存并检查 `/api/state` 回显 | 随机空闲端口 |
| `test_core_flow_endurance.py` | 3 分钟核心流程耐久测试：循环模拟按钮调功、功率变化心率随动、网页端各类编辑、LED 静默、设备模板和关闭 WiFi | 随机空闲端口 |
| `operation_gate.py` | 操作级测试门禁聚合入口：quick/full/device，输出 Markdown 报告并可写入真机验收证据 | 随机空闲端口 / 真机端口 |

```bash
# 完整 mock（覆盖全部 /api/xxx）
python3 tests/mock_server.py
# 浏览器访问 http://127.0.0.1:8080/ 调试前端
python3 tests/test_portal_config_save.py  # 自动化验证保存回显，无需真机
python3 tests/test_core_flow_endurance.py # 默认跑 3 分钟核心流程耐久测试
python3 tests/test_core_flow_endurance.py --minutes 90 # 需要长时间老化时手动加长
python3 tests/operation_gate.py --level quick # 开发期快速操作门禁
python3 tests/operation_gate.py --level full  # 提交前完整无设备门禁
python3 scripts/tools/device_acceptance.py init --board generic-c3 --operator "验收人"
```

### D. BLE 浏览器监控与网页固件刷写

| 文件 | 用途 |
|------|------|
| `tools/web/ble-monitor.html` | Web Bluetooth 客户端、全量 NVS 配置编辑器与 ESP Web Tools 刷写页；实时曲线支持四档时间范围、逐点读数、统计、暂停和 CSV 导出 |
| `tools/web/pages-experience.css` / `.js` | 功能分区、响应布局、首页视频播放与独立页面更新时间；不操作硬件 |
| `tests/test_pages_experience.cjs` | 固定时刻验证长按回滚、确认/超时、短按和页面时间信息 |
| `tests/test_pages_video_browser.cjs` | Range 分段视频预热、播放、缓冲反馈、主题换源保进度、章节跳转与移动端播放 |
| `tests/test_pages_experience_browser.cjs` | 两主题 × 六宽度真实操作、播放/暂停/逐步、减少动画、移动介绍/场景/锚点/主题、旧教程无残留与桌面导航 |
| `tests/test_pages_operation_demos.cjs` | 独立教学模型：持按/回滚/确认边界、草稿失败重试、0W 与连接交接 |
| `tests/test_pages_operation_demos_browser.cjs` | 浅深主题四宽度、真实控件与键盘持按、减少动画、离线、无 BLE/串口设备请求 |
| `tests/test_phone_operation_demos_browser.cjs` | 生产页控件与像素对齐、真实保存失败/重试/关闭、扫描与0W、跑步/名称/骑行、单屏与离线隔离 |
| `scripts/tools/build_phone_demo.py --check` | 检查手机屏幕来源与生产 HTML/CSS/JS 是否一致 |
| `scripts/tools/export_operation_demo.py` | 生成设备/手机双入口的独立离线交互 HTML |
| `scripts/tools/serve_ble_monitor.py` | 从 `tools/web/` 启动无缓存本地 HTTP 服务，默认 `http://127.0.0.1:8766/ble-monitor.html` |
| `scripts/tools/prepare_web_flash_site.py` | 获取 GitHub Release、验证 merged bin SHA256、生成固件索引与 manifest；独立生成 `site-info.json` 页面构建时间及源码提交 |
| `.github/workflows/deploy-web-tools.yml` | CI 成功或 GitHub Release 发布后部署 Pages；缺失完整固件时阻断覆盖 |
| `tests/check_ble_monitor.py` | 静态门禁，检查监控、刷写交互、Pages 工作流和门禁接入是否漂移 |
| `tests/test_prepare_web_flash_site.py` | 离线验证双板选择、SHA256、manifest、GitHub-only CLI、降级和路径安全 |
| `tests/ble_config_e2e.py` | 真机验证八组全量配置读取/修改、事务错误路径、NVS 重启持久化、GATT 重建，并恢复原配置 |
| `tests/test_ble_config_e2e.py` | 无设备验证 Config Service 小端帧、八组变更、连续且不重复的设备槽位和非法输入夹具 |
| `tests/device_profile_ble_harness.py` | 不启动 WiFi，通过 Config Service 临时切换另一 GATT profile，执行 selftest 后恢复八组原配置 |
| `tests/check_github_workflows.py` | 校验最小权限、CI→Pages 依赖、治理资产与 GitHub-only 发布契约 |

```bash
python3 scripts/tools/serve_ble_monitor.py
# 用 Chrome / Edge 打开 http://127.0.0.1:8766/ble-monitor.html
python3 tests/check_ble_monitor.py
python3 tests/test_prepare_web_flash_site.py
```

Web Bluetooth 首次连接必须由用户点击“连接设备”并在浏览器弹窗中授权；授权后可点“连接已授权设备”重连。页面会监控 BLE 断连、通知停更、功率/心率/踏频/跑步速度异常；曲线默认显示并保留整次页面连接会话，可切换 30 秒、2 分钟、10 分钟与全程窗口，逐点查看真实数值并导出 CSV 或含历史数据的 JSON 报告。历史只保存在当前页面内，最多 12 小时或 50000 个样本，刷新页面会开始新会话。

固件提供 BikePower Config Service 时，页面会读取 Core、Profile、Running、LED、Identity、Bridge 六组全部持久配置。修改只保留在浏览器表单，点击“保存到设备”后才执行带 revision 的 BEGIN → 六组写入 → COMMIT 事务；只有设备主循环完成校验并成功提交 NVS 后才显示成功。运动 Profile 或广播掩码变化会提示页面断开，设备随后重建 GATT 并重新广播。旧固件没有配置服务时页面显示降级提示，实时运动数据仍可继续监控。发布前使用 `python3 tests/ble_config_e2e.py --port <串口> --board <板型>` 自动检查全量读取、事务写入、重启持久化、重广播与原配置恢复；浏览器首次授权仍需人工点击。

GitHub Pages 只读取当前 GitHub 仓库的最新 Release。两个板型的 merged bin 与 `.sha256` 必须成对存在且校验一致，之后才会进入同源 Pages artifact；正式部署缺失任一项时失败并保留上一版站点。网页刷写需要 HTTPS、桌面版 Chrome/Edge 和用户主动选择串口。本地 `localhost` 可用于界面检查，但 `tools/web/` 源目录本身没有部署生成的 `firmware/latest.json`。

### E. BLE 广播项数据面门禁

`tests/ble_broadcast_monitor.py` 是真机自动化门禁：设备处于配网态时，脚本通过 `POST /api/config` 切换 `broadcast_mask`，同时保持 BLE 连接并统计通知。

覆盖场景：
- 全开：CPS、HRS、CSC、FTMS 功率/踏频字段都应有数据。
- 关闭功率：CPS 停止，FTMS 不再出现功率字段，心率和踏频仍正常。
- 只开心率：仅 HRS 持续通知，CPS/CSC/FTMS 停止。
- 只开功率：CPS 和 FTMS 功率字段正常，HRS/CSC 停止。

```bash
python3 tests/ble_broadcast_monitor.py --base-url http://192.168.4.1
python3 tests/check_ble_broadcast_monitor.py
python3 tests/operation_gate.py --level device --run-portal \
  --board generic-c3 --operator "验收人" --port /dev/cu.usbmodem101
```

`--run-portal` 会先用 `device_profile_harness.py` 分别验证 cycling 和 running：测试阶段强制 `broadcast_mask=7`，running 强制带 `--control`，逐 opcode 等待 indication，并按 moving → Stop 冻结 → paused Reset 清零且保持暂停 → Resume 恢复四阶段采集实际多样本，严格判断 RSC/Treadmill 累计增长或冻结。之后再执行广播项数据面与门户测试；harness 会在 `finally` 恢复原始 `sport_profile`、`broadcast_mask` 和测试期间可能改写的完整 running 持久配置。广播 monitor 若恢复原配置失败会直接判定 FAIL，不得以已完成数据采样掩盖配置污染。未传 `--run-portal` 时用 `--device-profile cycling|running` 声明当前固件实际 profile；门禁先验证当前 profile，再由 `device_profile_ble_harness.py` 通过 Config Service 临时切换并验证另一 profile，全程不启动 WiFi，最后恢复八组原配置。

### F. 串口日志工具

| 脚本 | 用途 | 运行模式 |
|------|------|----------|
| `serial_capture.py` | 一次性抓取串口日志；`--check-boot` 校验 ROM/复位启动并拒绝 panic/WDT/Backtrace/coredump | 前台阻塞，超时退出 |
| `serial_daemon.py` | 串口日志守护进程（后台常驻，自动让出烧录串口，识别重启与故障快照） | 后台 nohup |

```bash
# 一次性抓 30 秒
python3 tests/serial_capture.py --port /dev/ttyACM0 --duration 30
# device 验收使用严格启动判定；空日志、缺 ROM/复位标志或致命异常均返回失败
python3 tests/serial_capture.py --port /dev/ttyACM0 --duration 12 --check-boot
# 后台守护（不传 -p 自动探测端口：Linux /dev/ttyACM*、macOS /dev/cu.usbmodem*）
nohup python3 tests/serial_daemon.py > /tmp/serial_daemon.out 2>&1 &
# 也可显式指定端口
nohup python3 tests/serial_daemon.py -p /dev/cu.usbmodem101 > /tmp/serial_daemon.out 2>&1 &
# 检测到 ESP-ROM/rst/BikePower C 启动时自动切新文件
python3 tests/serial_daemon.py --split-on-reboot
# 关闭 panic/WDT/Backtrace 故障快照
python3 tests/serial_daemon.py --no-crash-snapshot
```

> 守护进程异步写入 `tests/logs/device_<YYYYMMDD_HHMMSS>.log`（保留最近 5 个，已被 `.gitignore` 忽略），烧录时自动让出串口、烧完自动重连，跨 Linux/macOS。默认按串口连接会话切文件；设备软重启但串口未断开时，会在当前日志中插入 `DEVICE REBOOT / BOOT BANNER` 分隔线。`--split-on-reboot` 可改为每次启动 banner 切新文件。检测到 `panic` / `WDT` / `Backtrace` 等关键字时，会生成 `tests/logs/crash_<YYYYMMDD_HHMMSS>.log` 保存最近上下文。停止：`pkill -f serial_daemon.py`。

> v4.0.0 起永久放弃设备内 OTA 与家庭网络配置；普通用户升级统一走网页端在线烧录，入口见 README 和用户手册。

### G. 压力测试

| 脚本 | 用途 |
|------|------|
| `run_stress.sh` | BLE 长连接 + 频繁通知压力测试 |

### H. 测试运行器（统一入口）

| 脚本 | 用途 |
|------|------|
| `test_runner.sh` | 统一入口，串联 host 单测 + BLE 自测 + 配网自测 + 压力 + 日志 |
| `operation_gate.py` | 操作覆盖门禁入口，按 quick/full/device 分层执行并生成报告 |

```bash
bash tests/test_runner.sh -d    # 仅 host 单测
bash tests/test_runner.sh -m    # mock 配网页保存测试（无需真机）
bash tests/test_runner.sh -e    # 3 分钟核心流程耐久测试（无需真机）
bash tests/test_runner.sh -b    # BLE 自测（需真机）
bash tests/test_runner.sh -w    # 配网自测（需真机配网态）
bash tests/test_runner.sh -a    # 全部
bash tests/test_runner.sh -s    # 压力测试
bash tests/test_runner.sh -l    # 串口日志
python3 tests/operation_gate.py --level quick
python3 tests/operation_gate.py --level full --build
python3 tests/operation_gate.py --level device --device-profile cycling --port /dev/cu.usbmodem101
python3 tests/operation_gate.py --level device --run-portal --port /dev/cu.usbmodem101
```

### I. 真机验收证据

`scripts/tools/device_acceptance.py` 把真机自动结果与按钮、LED、手机 Captive Portal 等人工观察按板型保存到 `tests/reports/device-acceptance-generic-c3.json` 或 `tests/reports/device-acceptance-m5stamp-c3.json`。

```bash
python3 scripts/tools/device_acceptance.py init \
  --board generic-c3 \
  --operator "验收人"

python3 tests/operation_gate.py --level device \
  --board generic-c3 \
  --operator "验收人" \
  --port /dev/cu.usbmodem101 \
  --run-portal

python3 scripts/tools/device_acceptance.py set \
  --file tests/reports/device-acceptance-generic-c3.json \
  --item led_patterns \
  --status PASS \
  --evidence "generic-c3：待连接慢闪、连接常亮、确认快闪"

python3 scripts/tools/device_acceptance.py validate \
  --file tests/reports/device-acceptance-generic-c3.json
python3 scripts/tools/device_acceptance.py validate --strict \
  --file tests/reports/device-acceptance-generic-c3.json
```

状态限定为 `PASS`、`FAIL`、`NOT_RUN`。`NOT_RUN` 不是通过；严格模式要求证据板型、当前固件版本和 Git ID 匹配，且全部 P0 项为 `PASS`。本地 `build_all.sh` 在证据存在时按板型收录到 release 总包，正式双板 GitHub 发布强制要求 generic-c3 与 m5stamp-c3 两份完整 P0 证据。

---

## 三、典型场景

### 场景 1：改了 `main/web/app.js` 后的最小验证

```bash
python3 tests/check_portal_js.py                    # TC-3a，必跑
python3 tests/check_portal_structure.py             # TC-3d
python3 tests/check_portal_render.py                # 渲染关于页并保存截图
python3 tests/test_portal_config_save.py            # mock 保存回显
python3 tests/test_core_flow_endurance.py --cycles 1 --skip-host  # 快速走一轮核心流程
python3 tests/mock_server.py                        # 本地浏览器手测
```

### 场景 2：改了 `main/wifi_portal.c` 后的完整静态门禁

```bash
for s in check_portal_js check_portal_structure check_config_consistency \
         check_nvs_schema check_board_desc check_tasks_wdt check_ble_advertising_fields; do
    python3 tests/$s.py || exit 1
done
```

### 场景 3：领域层（components/bikepower_domain）改动

```bash
make -C test && ./test/test_domain    # host 单测，不在本目录
python3 tests/test_portal_config_save.py  # 如涉及配网页保存字段，同步跑 mock 保存回显
python3 tests/test_core_flow_endurance.py --cycles 1  # 如涉及按钮/心率/网页核心流程，先快速验证
```

### 场景 4：固件生成前的 3 分钟核心流程测试

```bash
python3 tests/test_core_flow_endurance.py
```

默认跑 3 分钟并生成 `tests/reports/core_flow_endurance_<时间>.md`，覆盖模拟按钮短按/长按调功、功率变化心率随动、网页端首页与设置页编辑、LED 静默模式、设备模板、续期和关闭 WiFi。快速开发验证可用 `--cycles 1`，正式固件生成时由 `scripts/build_all.sh` 自动执行；如需半小时或 90 分钟老化，可传 `--minutes 30` 或 `--minutes 90`。

### 场景 5：完整真机回归

```bash
# 1. 烧正式固件
idf.py -p /dev/ttyACM0 flash
# 2. 串口确认启动
python3 tests/serial_capture.py --port /dev/ttyACM0 --duration 12
# 3. 当前 profile 的 BLE 服务与控制点（无配网页时分别在对应 profile 下执行）
python3 tests/ble_selftest.py --profile cycling 12 250
python3 tests/ble_selftest.py --profile running --control 12
# 4. 两轮独立扫描/连接/断开；第二轮必须重新发现同一 identifier 的设备
python3 tests/stage3_conn_test.py --port /dev/ttyACM0
# 5. 烧测试固件进配网态，跑 profile-aware、广播项和门户自测
idf.py reconfigure -DPORTAL_TEST_AUTO_CONFIG=ON && idf.py build && idf.py -p /dev/ttyACM0 flash
python3 tests/device_profile_harness.py --profile cycling
python3 tests/device_profile_harness.py --profile running
python3 tests/ble_broadcast_monitor.py --base-url http://192.168.4.1
python3 tests/stage5_portal_test.py --ip 192.168.4.1
# 6. 烧回正式固件
idf.py reconfigure -DPORTAL_TEST_AUTO_CONFIG=OFF && idf.py build && idf.py -p /dev/ttyACM0 flash
```

还需用标准客户端检查服务发现、订阅与控制点交互。上述命令只有在目标设备实际执行并返回成功时才可记为真机 PASS；离线 vectors/fake harness 不能替代这一步。

---

## 四、测试固件编译说明

### 正式固件（无自动配网）

```bash
idf.py build
# 产物：build/bikepower-c.bin（约 1MB）
```

### Release 固件（合并单文件 + 随附文档）

```bash
./scripts/build_all.sh          # 默认编译 generic + m5stamp
./scripts/build_all.sh generic  # 仅编译通用版
```

`scripts/build_all.sh` 是分发固件的标准入口。脚本会先运行 host 单测、mock 配网页保存测试、3 分钟核心流程耐久测试和静态门禁，再生成 `build/release/` 下的双板型合并固件、`.sha256`、`manifest.txt`、`test-report.md`、`core-flow-endurance.md`、`user-manual.md`、`images/` 与 release 总包 zip。

`test-report.md` 必须如实记录编译、host、mock、核心流程耐久、静态门禁、真机和人工项结果；未执行的烧录、BLE、配网、按钮或 LED 验证必须写明原因，不能按通过处理。`user-manual.md` 由 `docs/user/` 生成，更新固件交互时必须先同步源文档。总包命名为 `bikepower-c-v<版本>.zip`，用于一次性分发两个板型固件和随附文档；Git ID 保留在 manifest。

桥接真实数据面测试使用 `cps_peripheral_fixture.py`（macOS CoreBluetooth 独立 CPS 上游）与 `bridge_device_e2e.py`（开发板 HTTP + 下游 bleak）。必须先连接开发板热点，再运行夹具和 E2E；验证两样本临时测试、保存后切源、偏移/比例、0W、过期归零和重连，结束恢复原模拟配置。夹具不能代替真实功率计 DIS 兼容性验证。历史结果见 [门户报告](../docs/archive/23-core-portal-bridge-test-report.md)。

若 `tests/reports/device-acceptance-<板型>.json` 存在且匹配当前版本，构建脚本会复制到 `build/release/evidence/`，同时写入 manifest、测试报告和总包。无设备环境允许不带证据完成本地构建；`publish_github_release.py` 正式双板发布前会严格阻断任一板型证据缺失、Git ID 不一致、tag 未推送或 P0 未通过。

### 测试固件（带自动配网，用于配网门户自动化测试）

```bash
idf.py build -DPORTAL_TEST_AUTO_CONFIG=ON
# 启动后 BLE 就绪 3s 自动触发配网，便于 stage5_portal_test.py 等脚本全自动验证
```

> `PORTAL_TEST_AUTO_CONFIG` 是 CMake option，默认 OFF。正式发版编译不带此选项，测试编译传 `-DPORTAL_TEST_AUTO_CONFIG=ON`。两者代码一致，仅测试固件多一个启动自动配网钩子。

Windows 双实板免按键验收：用独立构建目录生成 `PORTAL_TEST_AUTO_CONFIG=ON` 测试镜像，保留另一份已经烧在接收板上且开关为 `OFF` 的候选镜像。用 ESP-IDF Python 运行 `tests/bridge_buttonless_windows.py --help` 查看串口、芯片 MAC、热点、上游 MAC、报告和恢复参数。脚本只写接收板应用区，临时切换本机 WiFi，默认测试 5 轮，每轮要求新扫描代次、同一上游、至少两帧合法通知及三次新鲜的非零功率/踏频观测；不保存配置，结束回刷原镜像、对比 NVS 有效载荷（不把 Blob 分块代际换位当成数据变化）并恢复网络。只读 HTTP 状态可在原阶段期限内再次读取，所有通信失败保留在报告里，不重发结果未知的写请求。不要从依赖同一无线网卡的远程终端中断脚本。只验证试验上游，不代表其他型号通过。

`tests/bridge_board_acceptance.py` 也可独立对已连通的测试门户运行；脚本单测：`python tests/test_bridge_board_acceptance.py`。

> 切换 option 后必须 `idf.py reconfigure` 或删 `build/CMakeCache.txt`，否则缓存不刷新。`scripts/flash_latest.sh` 已在 build 前自动执行 reconfigure，确保 `BIKEPOWER_GIT_SHA` / `BIKEPOWER_BUILD_TIME` 不沿用旧 CMake 缓存；若 `build_all.sh` 后残留 `sdkconfig.board.tmp` 缓存，脚本会先清理 `build/CMakeCache.txt` 再重新配置。

---

## 五、常见问题

### Q1：nmcli 连接 BPW_XXXX 报"缺少属性"

使用 `nmcli connection add` 显式创建连接而非 `nmcli device wifi connect`：

```bash
nmcli connection add type wifi ifname wlp1s0 con-name BikePowerTest \
  802-11-wireless.ssid "BPW_A1B2" \
  802-11-wireless-security.key-mgmt wpa-psk \
  802-11-wireless-security.psk "12345678"
nmcli connection up BikePowerTest ifname wlp1s0
```

上面的 `BPW_A1B2` 只是示例，实际 SSID 后缀与 BLE 名后缀一致（同一块板为 BP_XXXX / BPW_XXXX）。

### Q2：串口权限拒绝

```bash
sudo usermod -aG dialout $USER
# 重新登录或 newgrp dialout 生效
```

### Q3：测试固件不自动开配网

确认编译时传了 `-DPORTAL_TEST_AUTO_CONFIG=ON`。若之前编译过正式版，需清除 CMake 缓存：

```bash
rm -f build/CMakeCache.txt
idf.py reconfigure -DPORTAL_TEST_AUTO_CONFIG=ON
idf.py build
```

### Q4：bleak 连接超时（服务发现卡住）

重置蓝牙适配器后重试：

```bash
bluetoothctl power off
sleep 1
bluetoothctl power on
sleep 2
python3 tests/ble_selftest.py
```

### Q5：本机不能切换 WiFi（保持互联网连接）

- 用 `tests/mock_server.py` 在本地 8080 调试前端（零设备依赖）
- 动态配网测试改日再做，或换另一台机器执行

---

## 六、test/ 与 tests/ 合并评估（2026-06-29）

**结论：不合并**。两个目录职责不同，合并反而引入风险。

### 当前分工

- `test/` — 领域层 host 单测（纯 C）：`test_domain.c` + `Makefile`，产物 `test/test_domain` 已 gitignore
- `tests/` — 设备测试 + 静态门禁 + mock + 工具（Python/Shell，本目录）

### 评估过的方案

| 方案 | 改动量 | 优点 | 缺点 |
|------|--------|------|------|
| A. 合并到 `tests/host/` 子目录 | ~15 个文件路径改写 | 单一 tests/ 目录 | Makefile 路径变 `../../`，复杂 |
| B. 合并到 `tests/` 根 | ~15 个文件路径改写 | 最简单 | C 源码与 Python 脚本混杂 |
| **C. 保持现状（采纳）** | 0 | ESP-IDF 生态约定；Makefile 路径简单；零风险 | 两个测试目录仍存在 |

### 不合并的理由

1. **ESP-IDF 生态约定**：`test/` 是 ESP-IDF 官方约定放 host 单测的目录，与 `tests/`（设备测试脚本）语义不同
2. **Makefile 路径复杂化**：当前 `test/Makefile` 用 `../components/...` 引用领域层；合并后要改成 `../../components/...`，反而不直观
3. **影响范围大**：合并需修改 15+ 文件中的路径引用（规则、文档、CHANGELOG、skill、quality_gate.py、test_runner.sh、.gitignore 等），改动风险高于收益
4. **现有配置已正确**：`.gitignore` 已正确忽略 `test/test_domain` 产物，无冲突

### 影响路径清单（若未来仍要合并，需同步修改）

- `.gitignore`：`test/test_domain` → `tests/host/test_domain`
- `tests/test_runner.sh`：`HOST_TEST="./test/test_domain"` 与 `make -C test`
- `scripts/tools/quality_gate.py`：3 处路径引用
- `.trae/rules/best-practices.md`、`general-rules.md`、`workflows/test-coverage.md`、`workflows/pre-dev-checklist.md`、`workflows/context-engineering.md`
- `.trae/skills/release/SKILL.md`、`.trae/skills/real-device-test/SKILL.md`
- `AGENTS.md`、`docs/04-technical-reference.md`、`docs/test-coverage-analysis.md`
- `CHANGELOG.md`（历史记录，可保留旧路径）

---

## 七、Service Changed 重启恢复回归

`python3 tests/test_ble_bond_cache.py` 执行生产缓存同步代码，并覆盖布局已落盘、
未确认指示跨重启、已确认不重发、多 peer、满容量及晚读取失败。
安装 IDF 时直接提取其系统范围更新与编码函数；无 IDF 的 CI 使用明确标注的
host 范围替身。设置 `BIKEPOWER_TEST_REQUIRE_IDF=1` 可强制实际源码路径，
`IDF_PATH` 指向当前工具链；host 编译需 OpenSSL 开发头文件与库。

`ble_selftest.py` 检查两套 profile 的 Service Changed indication 特征存在；
`virtual_board_e2e.py --security` 若取得指示，严格验证四字节完整范围。
未取得指示仍记 NOT_OBTAINED；这些检查不代替真实绑定客户端跨重启的发送/确认。
见[设计与结果](../docs/dev/65-service-changed-reboot-recovery.md)。

## 八、已移除的脚本（历史记录）

| 脚本 | 移除版本 | 原因 | 替代 |
|------|----------|------|------|
| `ota_full_test.sh` | v3.1.6 | OTA 升级改为 HTTPS 在线下载，移除上传流程 | （在线 OTA 已于 v4.0.0 整体移除） |
| `ota_upload_test.py` | v3.1.6 | 同上 | （同上） |
| `ota_flow_test.py` | v4.0.0 | 移除在线 OTA 功能 | 无 |
| `ota_local_mock.py` | v4.0.0 | 移除在线 OTA 功能 | `mock_server.py` |
| `ota_serial_monitor.py` | v4.0.0 | 移除在线 OTA 功能 | `serial_capture.py` |

### Pages 串口刷写生命周期回归（无硬件）

```sh
npm ci --prefix tests/web-flash --ignore-scripts --registry=https://registry.npmjs.org
npm test --prefix tests/web-flash
# CI/Linux：安装无头浏览器；macOS 已装 Chrome 可改用 BP_BROWSER_CHANNEL=chrome
 tests/web-flash/node_modules/.bin/playwright install --with-deps chromium
npm run browser --prefix tests/web-flash
```

- DOM 回归直接提取真实 HTML 主题辅助函数，构造 `INSTALL + Installation failed`，断言不含“正在把 BikePower 固件写入开发板”。修复前实际失败，修复后通过。
- 会话测试覆盖取消/授权、安全上下文、manifest/大小/SHA256、网络/流式超时与 Abort、加载失败、重复点击、旧回调、锁未释放、断线、跨标签 Web Lock。`closed` 才清理串口和 Blob，无法清理则保持 busy 禁止重试。
- Chromium 加载真实 HTML 与 npm 固定的 ESP Web Tools 10.4.0 dist，仅模拟 SerialPort 和离线固件；经安装/Erase 确认进入上游初始化失败路径，不修改内部状态伪造安装结果，不访问真实设备。
- 安装结果完全由上游窗口显示；外层不依赖不存在的 install-button `state-changed`、不读取 Shadow DOM 推导成功。Shadow DOM 只保留原主题及中性说明增强，增强失败不影响会话安全。
- 上游错误路径会异步 reopen/reset/disconnect；极端情况下 Back 后仍可能停在 Connecting，外层无法安全抢占活跃 writer。保持禁止重复刷写、关闭页面后排障，不自动重试；这不是硬件修复或成功证明。
- DOWNLOAD 超时 30 秒并取消真实 fetch；3 分钟串口会话只警告，不强制中断写入。端口 open/close、上游擦除/reset 卡死仍采用 fail-closed，不宣称可安全取消。Web Locks 不可用时仍有本页互斥和浏览器端口独占，跨页不能仅靠本页状态保证。
- 真机初始化/写入/擦除、断电/拔线、BLE 广播、C3 UART 与原生 USB 复位、Pages 发布验收均须另行授权及人工验证，保持 `NOT_RUN`。

依据与取舍：复用 [ESP Web Tools 官方流程](https://esphome.github.io/esp-web-tools/) 与 [10.4.0 install-dialog](https://github.com/esphome/esp-web-tools/blob/10.4.0/src/install-dialog.ts)、[connect](https://github.com/esphome/esp-web-tools/blob/10.4.0/src/connect.ts)、[flash](https://github.com/esphome/esp-web-tools/blob/10.4.0/src/flash.ts) 的确认、错误与关闭边界，版本固定；动态 chunk 名与 dialog 入口属于版本绑定集成点，升级须同时更新并重跑浏览器回归。BikePower 不支持 Improv Wi-Fi，manifest 设等待为 0，不改变 C 固件。[WLED](https://install.wled.me/) 的浏览器/网络/数据线提示、[Tasmota](https://tasmota.github.io/install/) 的串口选择帮助及 [Espressif C3 排障](https://docs.espressif.com/projects/esptool/en/latest/esp32c3/troubleshooting.html) 用于恢复说明；不引入额外上传界面、新主题、自动重刷或降波特率策略。
