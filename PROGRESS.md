# BikePower C — 项目进度

> 当前行为：[技术参考](docs/dev/01-technical-reference.md)；早期重写背景见 [归档](docs/archive/01-cidf-nimble-rewrite.md)
> 当前固件版本：v4.5.3（候选，2026-12-13，编译通过待发布）；上一正式版 `v4.5.2`（tag `v4.5.2`，2026-12-08）；C + ESP-IDF v5.5.4 + NimBLE，ESP32-C3
> 主仓库：[github.com/MengEn-Ink/bikepower-c](https://github.com/MengEn-Ink/bikepower-c)
> 发布与部署：GitHub Release + GitHub Actions + GitHub Pages（唯一链路）

## v4.5.3 候选（修复桥接三问题）

- 用户反馈三问题：①部分型号功率计扫描识别率不足、识别到了也测试不通过；②删除已保存功率计记录有时删不掉，导致添加第二台出错；③从连接功率计页返回固定功率页后改动无法保存。三条均已在代码层修复并编译通过（正式镜像 1,205,072 B；测试镜像 1,206,304 B）。
- ① 扫描：兼容广播中 16/32/128 位 CPS 声明和 identity 地址；同地址空间合并分包，CPS 不会替换其他已展示的 CPS 槽位，无 CPS 时仅在扫描结束后展示有名字的未确认设备。① 测试：根据测量属性写入 Notify/Indicate 订阅位；只读或不可订阅时以 1 秒间隔持续读取，混合设备 4 秒无有效推送才启用读取兜底；主机会话回归覆盖无踏频的非零功率样本。
- ② 配网页删除：删最后一台自动切模拟并提示；`renderIdentity` 空设备兜底。③ 保存：`encode`/`save` 补默认值与明确失败提示，`copy_identity`、`replace_slot` 仅在真实桥接携带。设备端 `copy_identity` 只在真实桥接生效，`addr_type` 域层校验放宽到 0–3。
- 主机验证：领域 6251/0、`test_bridge_session.py`（桥接会话/功率计扫描含新增断言/桥接运行时）全 PASS、`test_portal_config_save.py` 新增两条用例 PASS、Badcase 门禁 PASS；`test_pages_exceptions.py` 因 worktree 缺 playwright 依赖未跑。
- 前一测试镜像（免按键进配网）识别并连接 R200 24125，收到 2 帧有效 CPS，但功率与踏频均为 0；仅验证接通和解析，不作为动态数据或当前镜像的放行证据。
- 前一候选包基于 `ad1f686`，已被本次复核修正替代，不能用于发版。本次主机领域 6251/0，桥接会话/扫描/运行时及配置保存回归通过。新版正式镜像的 P0 必须重新采集，4.5.2 的证据不可沿用。
- 复核构建实板：应用区烧录校验与启动通过；骑行 ERG 目标 250 W、实测约 247 W；八组配置与 NVS 持久化、原配置恢复通过。双次重连初测第二次 WinRT 服务发现不可达，独立复测通过；耐久 322.7 秒、10 轮、156 条 CPS 通知，无失败。
- 免按键双板：BP_4F4A 连续 3/3 轮通过，每轮 3 次新鲜非零功率/踏频观测（285–302 W、92–94 rpm），配置未变，生产模式镜像回刷校验通过；Windows 网络恢复首次轮询超时，后续读回确认已在线。删除与固定功率保存已过主机配置和浏览器回归，未作实板持久化专项；不宣称所有第三方型号或 RPA 重连场景已覆盖。
- 修复配置空白重复扫描、跑步里程逐拍截断、功率/踏频极值及设备分析解码不一致；Pages 长曲线光标改为有界查询。领域 6273/0，控制 mailbox、Badcase、页面审计/门户输入/恢复浏览器回归与 ESP-IDF 构建通过（应用 1,206,224 字节）；已独立运行 ASan/UBSan，不沿用上一版实板验收。测试口径与待验项见[性能与边界复核](docs/dev/78-performance-boundaries.md)。

## v4.5.2 正式发布（2026-12-08）

- 内容：桥接扫描分包覆盖与截断上报、发现/首包分阶段超时、临时测试样本资格解耦、配网页失败原因保留；新增 Windows 双板免按键验收脚本。
- 实板：P0 验收见 `build/release/4.5.2/evidence/device-acceptance-generic-c3.json`；双板 BP_4F4A→BP_3AEE 扫描 5/5、临时测试 4/5（260–294 W、87–92 rpm），复测因 Windows WLAN 驱动断开中断。
- P1 门户 HTTP、广播项数据面、实体按钮、WiFi 二次确认、LED、手机 Captive、配网退出、Zwift、跑步 App、跑步 BLE 仍 NOT_RUN；桥接多型号兼容性未取得证据。

## v4.5.1 正式发布（2026-12-03）

- 内容：桥接模式下真实功率 ≤0、上游断连或无有效曲柄数据时，功率与踏频同步归零，不保留旧踏频；修复全新 flash 或 NVS 整片覆盖后绑定 namespace 缺失导致首次配对永久失败；刷写页历史版本默认折叠。
- 实板 P0 5/5 PASS：ROM 启动、配置读写 E2E、骑行 BLE（CPS/HR/CSC/FTMS 18/17/17/17，250 W ERG 后 251 W）、20 次连接/断开重连、306.2 秒/20 轮耐久（729 条通知，0 失败）。
- 主机：领域 6250/0、Badcase PASS、ESP-IDF production 构建 PASS；应用 1203104 B（`0x125ba0`）。
- 发行：`build/release/4.5.1/`，merged SHA256 `6e01f263490a55baed746abcdb8e8bac9adee8127adb029c3268807213d13dd1`，GitHub Release https://github.com/MengEn-Ink/bikepower-c/releases/tag/v4.5.1 。
- P1 门户 HTTP、广播项数据面、实体按钮、WiFi 二次确认、LED、手机 Captive、配网退出、Zwift、跑步 App、跑步 BLE 仍 NOT_RUN；上游功率计物理断电与真实 BINAVI 骑行待人工确认。

## v4.5.0 正式发布（2026-12-01）

- 内容：桥接复位三处竞态修复、独立速度计删除、配网页信息收敛与配网调功按钮、编译日期 `yyyy-MM-dd`、WiFi/BLE 监督与按钮/DNS/HTTP 恢复。
- 实板 P0 5/5 PASS：ROM 启动、配置读写 E2E、模拟 FTMS 骑行、3 轮含 2 次复位重连、321.8 秒/10 轮耐久；用户确认上游断电恢复与配网短按减/长按加。
- 主机：领域 6250/0、配置 302/0、10 分钟核心流程 47 循环、Badcase 0；20 个浏览器脚本全通过。
- 发行：`build/release/4.5.0/`，merged SHA256 `25daa0e482b8529047567adcc4f1a152446c5f258f6bc96a2ae2e523d466c659`；Release https://github.com/MengEn-Ink/bikepower-c/releases/tag/v4.5.0 。
- P1 门户 HTTP、LED、跑步、手机 Captive、Zwift、多客户端满容量仍 NOT_RUN；旧失败证据保留。

## 桥接复位全零三处修复与最新候选验收（2026-11-30）

- 定位并修复三处缺陷：异步回调时间比主循环采样稍新导致无符号超时；可选名称/DIS全范围UUID读取pending约30.5秒拖断功率链路；成功回调前同上游central断开被尚无句柄过滤，永久connecting。生产host先RED后PASS；改回绕安全时间差、GAP/DIS范围句柄直读、当前代次/角色/地址提前断开接纳。SDK/安全/GATT缓存未改，Host查询仅诊断块。
- 三处组合0A55B652…候选5轮35秒/4次开发板复位恢复及5分钟301CPS全非零PASS；常量集中/sizeof整理后重建、重烧最新SHA256 `768487E22E58BA4B2EAA044D647A48CC0B79C76BE53AD76971EBC100C67048FE`、应用1203104B。DIAG OFF/WARN/开机测试配网OFF，仅应用0x10000写入，独立verify/ROM启动PASS。
- 最新指纹3轮35秒含2次开发板复位均35CPS全非零/34同源踏频/35新鲜遥测；另5分钟300CPS全非零、299踏频差分/新鲜遥测，free最低130372B/largest114688B、CPU峰值2.40%、堆首末相同，通知失败/分配失败/锁跳过增量0。main栈历史最低572B继续关注。NVS48→48全部有效记录不变，最后复位交接31CPS全非零/30踏频，连接释放。开发板复位不是上游物理断电，BLE态资源不是WiFi差分。
- 软件最终会话/领域6250/0、NVS3605、快照/配网按钮/关键边沿/监督/DNS、FTMS/广播/多客户端/协议3项PASS；本轮mock/host600.6秒76循环PASS，配置302/0与Badcase/diff/IDF构建PASS。完整quality_gate与当前镜像完整虚拟矩阵未跑，专项不冒充聚合。
- 候选严格门禁仍BLOCKED：P0 PASS3（启动/重连/5分钟）、NOT_RUN2（全量配置/FTMS实板），Windows只读前置仍未配对；P1十项及上游断电/实体按钮/热点未验。旧失败证据保留，未提交/推送/新tag/Release，宏仍4.4.2+8daed71 dirty候选，非新正式发行。WiFi仍手动+300秒闲置，不常驻。完整结果 `tests/reports/bridge-race-fix-20261130/test-report.md`，最新候选留板供补验。

## 修复候选重新烧录与发版阻断（2026-11-29）

- 用户要求烧录、重测并走发版。现已将SHA256 `013BF5B7E48B0EFC3680F778095A390C642E8836B694E9935CDF0518FEFC74D6` 修复候选烧入BP_3AEE，仅写应用0x10000；完整Flash私有备份、独立verify/ROM启动PASS，首次启动前NVS逐字节保持，测试后48项有效记录无变化。
- 真机5分钟连续真实桥接PASS：300CPS/280非零、295新鲜同序遥测、uptime推进300s/boot保持；free最低130264B、largest114688B、CPU峰值8.55%，首末堆相同。BLE态，不作为WiFi开关差分。
- 恢复FAIL：三轮计划第2轮开发板复位后31CPS全0W/无踏频，第三轮中止；追加90秒窗口91CPS全0W。被动扫描可见上游广播但未定位根因，WARN串口无新增阶段日志。双次下游连接断开PASS；最终读取NVS硬复位后30CPS/28非零与同源踏频恢复，不覆盖失败。
- Windows只读前置确认目标未配对，未进入全量配置写入或FTMS控制，因此ble_config_rw/ble_cycling P0 NOT_RUN。物理按钮/配网/LED与完整虚拟矩阵仍未验。相关软件/领域6250/NVS3605/静态/浏览器复跑PASS，本轮mock/host耐久600.6s/76循环另计。
- 正式严格证据门禁BLOCKED：ble_reconnect FAIL、ble_config_rw/ble_cycling NOT_RUN。未改版本号、未commit/push/tag/Release/Pages部署，既有正式v4.4.2不覆盖；新候选留板、连接已释放。报告 `tests/reports/release-retest-20261129/test-report.md`。需完成正常系统配对或干净中央控制验收，并定位重复复位恢复失败后再发版。

## 速度计移除与配网稳定性修复（2026-11-29，本轮本地）

- 用户确认删除独立骑行速度计，配网态不屏蔽调功，其他问题继续优化。已删除领域/BLE/API/网页/NVS旧键入口与派生速度计，跑步配速和原FTMS兼容保留；CSC仅曲柄5B/Feature0x02，消除轮速累计与桥接11B尾部问题。
- schema继续15、显式快照wire不变；合法schema14校验后迁移，既有15直接读，旧JSON速度字段忽略。NVS生产3605断言及旧快照加载→保存→重启/身份保持PASS，未知schema保持拒绝。
- 配网短按减一步/长按继续增加，只忽略二次确认那次松开，不重复启热点；真实桥接、ERG、机器人目标限制保持。独立8槽静态按钮队列预留DOWN/UP，溢出取消不完整按压；事件时间/press_id隔离，1秒空闲GPIO复核/心跳、3秒健康deadline与回绕保护。
- HTTP正文5秒总deadline、socket1秒超时；DNS任务拥有socket、100ms接收超时/错误退避/200ms退出等待，未退出禁止释放网络资源和重启新DNS。recovery_guard给WiFi启停/BLE停止15秒嵌套总监督，异常记录并复位、不强删协议栈任务；正常退出不重启。网络仍主任务同步，TWDT默认告警保持，未冒称全部卡死根因关闭。
- 软件PASS：领域6250/0、NVS3605、新配网/按钮/监督/DNS生产host回归、原runtime/Feature/协议3项、运动控制/多客户端/配置/桥接/安全/HTTP容量故障；10分钟600.6秒121循环PASS。浅深320/390/1440核心页面PASS，深色额外无速度计DOM/API断言；配置302/0、tasks11/0、done15、JS/Badcase/diff/派生同步通过。虚拟控制器9项PASS，不等于全量虚拟固件矩阵。
- 最终编译PASS：IDF5.5.4 `build/bridge-recovery-check`，PORTAL_TEST_AUTO_CONFIG=OFF，应用1202416B、SHA256 `013BF5B7E48B0EFC3680F778095A390C642E8836B694E9935CDF0518FEFC74D6`，内联109565B/110KiB预算。首次错误Python缺click后改显式IDF Python成功，测试日志/bool/POSIX替身错误均修，不降低判据。
- 本轮未再次烧录、未实板验收新镜像/物理按钮/热点退出/内存，也未提交推送发版；板上仍前次候选。原自动恢复及低堆FAIL保留，WiFi闲置关闭不变。结果在本地 `tests/reports/stability-fixes-20261129/test-report.md`。

## 候选版本稳定性审查（2026-11-29）

- 用户反馈自己测试没有问题，作为本轮人工反馈记录，不覆盖此前自动复位失败。比较范围为当前已烧候选（8daed71+本地修复）对正式v4.4.2/9ada47c；v4.4.1→v4.4.2已发布优化另列。
- 软件：领域6250断言、持久存储3589断言及配置/桥接/控制/广播/多客户端/跑步/停止边界回归通过；10分钟mock/host耐久603.4秒、76循环PASS；浏览器320/390/1440px核心流程、配置一致性305/0、Badcase PASS。未完成当前镜像全量虚拟固件与实物多模式矩阵。
- 真机只读约300秒：301CPS/279非零，300组合遥测中292不同序号（8重复不作新鲜帧），uptime推进299秒、boot未变、通知失败/分配失败/锁跳过增量0；CPU最大18.78%，主任务栈历史余量620B。free窗口最低59968B、largest最低47104B、首末63528→63492B；lifetime minimum39956B不等同此窗口新低。整体FAIL：未达测试80KiB堆门槛，通知/推进子项通过。全窗口ST_WIFI_CONFIG，未取得AP客户端数/HTTP成功/同条件WiFi开关差分，不声称常驻峰值通过。
- 发布阻断/待修：速度/轮径/浮动快照漏字段（3123/700/17→4500/670/5）、旧schema14合法CRC快照拒读、桥接隐藏速度应用返回成功却未生效、CSC1Hz累计误用50ms及桥接有效5B却发送11B、过期二次确认仍触发WiFi。原runtime3→5参数与CSC Feature2→3测试漂移也未修，临时夹具通过不等同原入口全绿。
- 卡死风险：HTTP/底层NimBLE停止无整体deadline、慢请求无总时限、按钮队列满丢关键边沿/局部任务无健康监测、DNS生命周期边界；多数相关源码对正式基线无diff，未证实为用户卡死唯一根因。当前任务WDT5秒但PANIC未开，仅告警；WiFi态屏蔽调功按钮，永久停留会持续屏蔽。
- 建议保留手动开WiFi及闲置关闭，先闭合持久化/CSC与有界退出/按钮保护再评估会话常驻。详细审查与原失败证据保存在本地 `tests/reports/stability-review-20261129/review.md`。本轮只审查/测量/记录，未修生产缺陷、未取消WiFi超时、未再次烧录/提交/发布；连接已释放。

## 桥接候选应用区烧录实测（2026-11-29）

- 已将本轮候选烧入 USB 通用开发板 BP_3AEE，仅写0x10000应用区；完整Flash私有备份、原分区相同、写入/独立verify摘要校验PASS。候选1203472B，SHA256 `C342BBB1B2C7D8C7F63B9FC5252FCA0FEBEA8630E218544A125CB1AFC3BEA611`。烧录后首次启动前NVS逐字节相同；测试后用户配置/身份/绑定密钥有效记录保持，内部gatt_cache/PHY变动单列。
- PASS：ROM启动检查、下游两次独立扫描连接断开、两轮各15快照遥测/CPU/RSSI/退订重连、堆观测最低130304B。已保存真实桥接与 BP_4F4A 未改；首轮25CPS/22非零及同源踏频取得。
- FAIL/未闭合：两次开发板复位恢复回归出现Windows GATT Unreachable；后续90秒90CPS全0W。上游独立短测8CPS PASS并已释放。最后再次检查20秒21CPS/19非零及87–90rpm示例恢复，不能用最终成功抹掉失败。
- 实际热点页面、上游物理断电计时、5分钟耐久、完整配置事务与FTMS控制NOT_RUN。JTAG诊断受本机USB驱动限制未取得，未改驱动/清配对/改MAC。所有探针连接释放，候选留板给用户验收，不记全部通过；未提交/推送/发版/部署。证据与接续步骤在本地 `tests/reports/bridge-flash-20261129/test-report.md`，私有Flash/NVS不交付。

## 单设备重连与页面日期修复（2026-11-29，本轮本地）

- 基线 HEAD `8daed71` 已包含服务发现原地重试与第一轮信息收敛；本轮补单上游 60 秒连续定向连接、250 ms 重试间隔、失败同地址会话重建，保持多设备轮转、临时测试和手动暂停边界。未写 NVS、未改配对、未硬编码 BP_4F4A 地址。
- 页面补手动展开保持、已读 DIS 回读缓存、未提供字段隐藏、首选重复去除；正常 LIVE 不显示重试/倒计时，广播服务依据配置而非写死 App 订阅。本机固件与 DIS 身份区分；CMake 编译日期固定 yyyy-MM-dd，旧乱码尾部/非法日期前端处理。
- PASS：WSL 全套领域（6250/0及桥接/主备/遥测）、生产桥接会话/扫描/runtime ASan/UBSan、协议向量3项、桥接静态12项、浅深两主题320/390/1440px完整浏览器流程、JS/结构/配置一致性/Badcase、派生来源与离线手册。内联111690B，原110KiB限额保持。
- 编译 PASS：旧 `build/release-prod` 缓存引用旧工具链失败，不删已有缓存；隔离 `build/bridge-recovery-check` 采用受支持工具链，1173步全部完成，应用镜像1203472B，`PORTAL_TEST_AUTO_CONFIG=OFF`，编译日期2026-11-29。初轮替身unused TAG及浏览器route回调错误已修并复验。配置一致性最终305/0；候选仅验证产物，不作为正式发行包。
- 补测 PASS：离线双次重连 harness（两轮独立扫描/连接/断开）；测试虚拟环境缺 pyserial 的初次启动失败保留，改用已具备依赖的 IDF Python 环境通过。应用镜像 SHA256 `C342BBB1B2C7D8C7F63B9FC5252FCA0FEBEA8630E218544A125CB1AFC3BEA611`。
- NOT_RUN：当前候选 BP_4F4A 断电/再上电无线恢复计时、实际手机热点/下游连续通知；不将历史0.3秒复位建链套用本轮物理断电验收。未烧录、未提交/推送、未发版/部署，保留既有不相关dirty文件。

## Pages 全宽柔和视觉与连接态修复（2026-12-18）

- 连接态布局：`device-status.js` 将 `#telemetry-bar` 从 `.masthead-right` 移到顶栏之后；桌面端显示为顶栏下方独立圆角状态带，900–1100px 顶栏保持单行并压缩帮助与连接胶囊文案，移动设备状态页改为 56px 顶栏下的三列遥测带，连接后不再遮挡导航、GitHub 或右侧工具。
- 全宽布局：桌面 `.wrap` 改为 `width:100%;max-width:none;border:0`，页面与主面板同色，`ide-dock` 与 `ide-status` 全宽贴边；`--site-width` / `--home-width` 提升至 1440px，首页视频区独立限制在 1180px 居中，消除两侧画框留白并保留阅读节奏。
- 柔和表面：亮暗主题新增低对比度透明 `--line` / `--line-soft` / `--line-strong` 与 `--surface-hairline` / `--surface-shadow-soft` / `--surface-shadow` 令牌；首页平台条、视频章节、功能卡片、刷写 Swap 卡片、手册章节、实时监控、通知检查器、健康检查、设备状态与移动引导统一改为圆角表面、间距分层和轻阴影，减少硬边线和 1px 实线网格。
- 回归测试：`test_device_status_browser.cjs` 断言遥测条位于顶栏下方、全宽且不与导航/右侧工具重叠；`test_pages_layout_browser.cjs` 断言主面板全宽、无左右边线、页面与主面板同色、宽屏内容利用更多横向空间及柔和表面令牌；`check_ble_monitor.py` 增加全宽与遥测带静态门禁；`sync_user_docs.py` 同步离线手机手册。
- 细节续优化：刷写页 `progress` 改为自定义空轨道与金色/绿色填充，未下载时不再显示浏览器默认满格条；比对页 `compat-context`、`compat-permissions`、`compat-existing`、`compat-handoff` 与采集卡片改为圆角软表面，移除硬底边线；`test_pages_layout_browser.cjs` 与 `test_pages_capture_browser.cjs` 增加对应样式断言，离线手机手册同步。
- 验证：96 项 Node 测试、20 个浏览器入口、17 项站点生成测试、BLE 监控静态门禁、离线手机手册同步、Badcase 0、配置一致性 302/0、Markdown 103 文档 0 错误、docs 门禁 80 PASS / 2 WARN / 0 FAIL 全部通过。真机 `BP_`（`generic-c3`，固件 `4.5.3`）只读遥测 E2E 两轮通过：每轮 32 条通知、8 个完整快照，空闲堆最低 130624 / 130724 B，CPU 峰值 3.52% / 3.44%，RSSI -29 / -30 dBm，uptime 推进、退订与重连通过；串口 `/dev/cu.usbmodem101` 在线，本轮未刷写以避免覆盖 NVS。详见 [docs/dev/75-pages-video-demo-and-audit.md](docs/dev/75-pages-video-demo-and-audit.md)。

## Pages CSS 深度清理与视频响应优化（2026-12-18）

- CSS 清理：`tools/web/pages-experience.css` 删除历史 `.button-demo` 旧教学样式、无效选择器与重复覆盖声明，合并 80 组同选择器基础规则；859 行 / 76,151 字节收敛为 674 行 / 61,985 字节（规则块 829→644，声明 2,771→2,283，体积约 -18.6%）。清理前后在 320–1600px 边界宽度、亮暗主题、桌面全部模式与移动引导下计算样式 0 差异，关键截图 0 像素差异。
- 视频资源：暗/亮两版从原始 1080p 源重压为 1280×720 / 30 fps / H.264 High L4.0 `yuv420p` / CRF 25 / GOP 60，AAC-LC 80 kbps 单声道 48 kHz，`moov` 位于 `mdat` 前；暗色 3,142,671 字节（372 kbps）、亮色 3,087,611 字节（366 kbps），较原 5.9 MB / 5.8 MB 各降约 47%；音频 -16.5 LUFS、真峰值 -1.0 dBFS，无单声道降混削波。
- 播放响应：首屏保持 `preload="none"` 不请求视频；悬停先取 metadata、停留 140 ms 后升级 auto，键盘聚焦 / 按下 / 触摸 / 点击立即预热；新增可访问的加载与缓冲状态层（加载、缓冲、切主题、失败重试），播放 Promise 分类处理 `AbortError` / `NotAllowedError` / 加载失败；播放中切换主题等待 `loadedmetadata → seek → seeked` 后恢复进度、控制条与播放状态；章节跳转等待 metadata 与 `seeked` 再播放。
- 回归门禁：新增 `tests/test_pages_video_browser.cjs`（真实 HTTP Range 分段：首屏不请求、预热、播放、缓冲提示、换源保进度、章节跳转、移动端触摸）；`tests/check_ble_monitor.py` 增加 4 MB 上限、faststart、状态节点、预热与缓冲层检查；浏览器入口增至 21 个；离线手机手册同步。
- 验证：96 项 Node、21 个浏览器入口、17 项站点生成、BLE 监控静态门禁、离线同步、Badcase 0、配置一致性 302/0、Markdown 103 文档 0 错误与 docs 门禁全部通过；两份视频完整解码通过。详见 [docs/dev/75-pages-video-demo-and-audit.md](docs/dev/75-pages-video-demo-and-audit.md)。

## Pages 首页视频演示与网页端复核（2026-12-18）

- 首页视频：桌面最简首页改为居中主视觉，保留唯一主操作“打开固件刷写”，新增次要入口“观看使用演示”；接入使用演示视频与 1280×720 封面（视频现网约 3.0 MB，见上方 CSS 与视频响应优化），`preload="none"` 不拖慢首屏，提供播放覆盖层和 4 个章节跳转（上电连接 / 按钮调功 / 长按配网 / 手机保存）。
- 移动端与手册：移动只读引导页新增“视频演示”导航与同源视频区，页头补 GitHub 仓库入口；离线手机手册同步并改写相对路径；手册页头和第 3 章“按钮日常操作”增加视频入口，可返回首页演示。
- 网页端复核：更新 title/description/OG/Twitter 并补视频封面分享图；本地预览服务支持 HTTP Range（206 / Content-Range / Accept-Ranges），视频可拖动；去除相关标题负字距，保持 9px 圆角、44px 触控目标、亮暗对比度与单主操作预算，900px 边界和短屏无横向溢出。
- 资源：`tools/web/usage-demo.mp4` 为火山引擎豆包语音 Doubao TTS 3.0 · 云舟 3.0 配音净版（约 67.5 秒，H.264 + AAC；网页版 1280×720，约 3.0 MB，-16.5 LUFS，真峰值 -1.0 dBFS）；封面 `tools/web/usage-demo-poster.jpg` 86 KB。
- 细节复核：首页内容统一 1080px 内容轴，视频/章节条/平台条/功能卡片左右对齐；移除固件假进度线并改为状态点；视频初始隐藏原生控制条，播放后显示；900–1100px 未连接首页恢复单行导航；移动导航芯片按宽度切 5 列/2 列，去除相关负字距，强化卡片与标签在亮暗主题下的边界层级。
- 验证：96 项 Node 测试、20 个浏览器入口、17 项站点生成测试、BLE 监控静态门禁、离线手机手册同步与 Badcase 门禁全部 PASS；实际 Chrome 验证视频播放、章节跳转和手册入口。详见 [docs/dev/75-pages-video-demo-and-audit.md](docs/dev/75-pages-video-demo-and-audit.md)。

## Pages 审美升级（2026-12-18）

- 视觉系统：暖纸色亮色画框（`#e8e3d8` / `#fbfaf7` / `#f4f0e7`）与墨黑暗色主题，保留琥珀金唯一主操作；顶栏改品牌方章、下划线激活导航、统一 44px 工具按钮。
- 首页：大号 `BikePower C` 字标、品牌水印、硬件规格栏与金色左缘固件状态条；收紧纵向节奏，1440×1000 下视频区约从 512px 开始；视频元信息条与 16:9 画面一体、章节改分段轨道；平台条改矩阵、功能区改编辑式引言与 2×2 细线卡片。
- 移动端：60px 页头、规格眉题、2×2 平台网格、5 / 2 列分段目录、计数器章节标题、编号场景与能力网格、深墨电脑端交接卡；离线手册同步生成。
- 验证：96 Node、20 浏览器入口、17 站点生成、BLE 静态门禁、离线同步、Badcase 0、配置一致性 302/0、Markdown 103 文档 0 错误全部通过；实际 Chrome 复核视频播放、controls、章节跳转、主题切换与移动 GitHub 入口。详见 [docs/dev/75-pages-video-demo-and-audit.md](docs/dev/75-pages-video-demo-and-audit.md)。

## Pages 文案复核与去时长化（2026-12-18）

- 去掉全站“67 秒 / 67 SEC”时长话术，首页与手册统一为“使用演示 / 观看演示”，保留章节时间点导航；同步 meta、移动引导、离线手册与视频 aria-label。
- 修正事实口径：桥接校正统一“固定偏移 / 比例 / 不校正”；真实桥接等待保持 0 W、不回退模拟；手册改为支持两个下游连接、仅在控制 / 配置 / 服务表切换时保留一个操作端；刷写七步流程对齐“下载并准备固件 → 开始刷写（选择串口）”。
- 统一首页与移动话术：`04 FEATURES`、常见使用场景、排查蓝牙适配差异、电脑端工具、与各平台无官方认证或合作关系；`operation-demos.js`、`device-status.js` 与 `docs/user/01-quickstart.md` 同步。
- 验证：96 Node、20 浏览器入口、17 站点生成、BLE 静态门禁、离线同步、Badcase、配置一致性、Markdown 与 docs 门禁通过；实际 Chrome 复核视频与页面文案。详见 [docs/dev/75-pages-video-demo-and-audit.md](docs/dev/75-pages-video-demo-and-audit.md)。

## Pages 主题自适应演示视频（2026-12-18）

- 新增暖纸亮色版 `usage-demo-light.mp4`（约 67.5 秒；当前网页版 1280×720 / 30fps / 约 2.9 MB）与 `usage-demo-poster-light.jpg`，复用原配音和四章节时间点；暗色版同步优化为 1280×720 / 约 3.0 MB。
- 页面按 `data-theme` 自动选择视频与封面，播放中切换主题保存时间并继续播放；视频元信息条、边框、封面与页面亮暗主题统一；`preload="none"` 下播放前不请求视频。
- 移动端、离线手机手册及 `sync_user_docs.py` 路径改写同步；新增双资源打包、主题切换与离线路径回归。
- 验证：96 Node、20 浏览器入口、17 站点生成、BLE 静态门禁、离线同步、Badcase、配置一致性 302/0、Markdown 103 文档与 docs 门禁通过；实际 Chrome 验证亮/暗视频播放与播放中主题切换。详见 [docs/dev/75-pages-video-demo-and-audit.md](docs/dev/75-pages-video-demo-and-audit.md)。

## Pages 主题与体验完善（2026-12-17）

- 连接门：连接成功后解锁蓝牙工具并停留在当前页；未连接 BLE 深链先回首页，连接后再进入目标工具；背景 `inert` + 焦点循环 + 关闭恢复焦点；倒计时与“立即进入”恢复可点击。
- 最简首页与渐进披露：默认停留首页，只保留固件刷写与功能介绍；未连接隐藏全部 BLE 导航、工具页和状态栏，连接后才显示，断开后回首页；FAQ 页面及入口隐藏，故障排查保留在手册第 14 章；移动端仅保留功能介绍、四步操作说明与电脑端指引，移除刷写和蓝牙连接入口；设备按钮交互演示撤出，保留文字与状态图，后续改视频演示；导航补 GitHub 图标外链。
- 视觉与布局：桌面恢复 264px 左侧目录、灰底画框与 `border-x` 主面板；卡片统一 9px 圆角并移除卡片投影/装饰渐变；手册长文用 Source Serif 4；平台条压缩、章节分组与说明；操作演示板改石墨/金色。
- 短屏与状态页：1366×768 首访默认收起底部面板且监控不被遮挡；刷写页“下载并准备固件”移到升级说明前；设备状态页去重复主题按钮、未连接隐藏空指标、空图表显示空状态。
- 性能与可达性：MyWhoosh 151 KB → 18 KB；手机演示源码按需加载；补 OG/Twitter/canonical、noscript、skip link、唯一 h1、粗指针 44px；亮暗 `--faint` 等对比度达 AA；部署不再复制内部 `device-status-mobile.html` 原型。
- 验证：完整 20 浏览器入口、96 Node、17 站点生成、BLE 监控静态门禁、离线手册同步、Badcase 0、Markdown 102 文档 0 错误、docs 门禁 80 PASS/2 WARN/0 FAIL；`operation_gate --level quick` 的 Pages/BLE 监控/门户/站点生成等 Web 相关项全部通过，本地整包另有两个非 Web 环境项失败（Python 3.9 asyncio 0.02 秒超时、macOS 缺 `openssl/sha.h`）；详见 [docs/dev/74-pages-aihero-refinement.md](docs/dev/74-pages-aihero-refinement.md)。真机蓝牙/串口/手机分享未执行；未改固件、BLE、NVS 与版本号。

## Pages 通用文案与配图（2026-11-15，本地待上线）

- 当前分享入口和面板去掉闲鱼/售卖，按通用功能/平台/操作说明生成与分享。TXT改名为BikePower文案参考.txt，离线预览同步；配图动态生成或固定说明图已提问，尚未选择/制作/接入。文字部分本轮验证另登记，不把配图需求计为已完成。未提交、推送或部署。

## Pages 客户文案精简（2026-11-15，本地待上线）

- 客户文案以功能特点、支持平台、怎么使用为主，标题“BikePower 蓝牙运动助手”；不输出芯片型号、已刷固件、DIY、协议/遥测术语。商品补充资料选填，不造待填占位；版本仅用于卖家核对，复制/分享与短版固定提示保持。手机项目介绍去芯片术语，TXT与离线HTML同步生成。
- 本次语言回归：完整96Node、分享29浏览器专项、打包17/17、离线同步/结构语法/diff检查均PASS，双主题截图已查看，详见 docs/archive/31-pages-listing-share.md；完整20浏览器入口未再全量运行。没有提交、推送或部署；真实手机分享/闲鱼发布仍未验证。

## Pages 分享完整恢复与分析修复（2026-11-15，本地待上线）

- 用户明确要求参考旧闲鱼话术恢复完整功能；重新接回右上角图标、脚本/样式和dialog，同步离线手册。保留旧文案结构，不保留刷等级、全平台通用、精准/最稳、低价/销量/现货及固定拒退承诺，旧10W/长按3秒操作改为当前语义。
- 模板增加按键调功与配套电脑分析（比对、通知解析、健康检查、遥测条件），商品资料折叠、正文先行，标题/正文/整段独立复制，固定须知导出附加；非法/未知/未填版本分层，所有功能取消不套骑行平台，手动编辑保持。
- 健康报告依据步骤得出ok/warnings/issues/incomplete，完成不当通过；蓝牙可用性缺失/异常不记true，通知频率按实际观察时长、报告保存统计元数据，不宣称无线丢包率。配对异常边界不改，连接容量不再全版本断言单下游。
- 当前96Node、模板7项/健康5项、分享29专项、完整20浏览器入口串行全PASS，17打包、300常量/离线同步与BLE Monitor静态PASS，手机演示与生产配置页0像素差异；最终空文案门禁分享29专项也复验通过。结果见本地文档 docs/archive/31-pages-listing-share.md。Badcase普通入口PASS，但会跳过dirty页面；新增JS/CSS仍未跟踪，不代表可提交发布状态。
- 本轮不提交/推送/部署、不改固件或烧录，不扩展认证/类目准入保证。实体iOS/Android键盘、真实分享接收和闲鱼发布NOT_RUN。

## Pages 移动端售卖文案分享（历史本地实现，当前状态见上节）

- 手机首页右上角新增分享图标，打开可编辑实体设备说明面板；成色/瑕疵/配件/已装版本、实际功能、本件实测平台、详细/精简即时生成，手动编辑保护与核对确认保持。
- 同源本地模板、复制优先/系统分享增强；失败手动降级，取消不自动复制/发布。不读取设备配置，不带站外链接/配置隐私，非官方认证和模拟/真实来源边界明确；闲鱼类目及硬件认证准入仍须卖家核验。
- 分享专项29组、模板5项、当前89Node、17打包、300常量检查和离线同步通过；20浏览器入口均分批取得PASS，初轮蓝牙分类15/16不一致FAIL保留，后由并行工作修复并复验。手机演示与生产配网页0像素差异；iOS/Android实物软键盘、真实分享目标和闲鱼发布NOT_RUN。
- 本执行未提交/推送/部署；执行中共享工作区另有136f7c0提交，夹带部分分享入口/手册，但新增JS/CSS与生成器尚未完整提交，不能声称线上分享已完整上线。并行离线生成覆盖的分享逻辑已重新同步并通过29组最终复验。固件、BLE、NVS、SDK和版本不变。详见本地文档 docs/archive/31-pages-listing-share.md（尚未提交）。

## v4.4.2 正式版发布（2026-11-14）

- 发布：GitHub Release `v4.4.2`（正式，非 pre-release），tag 指向 `9ada47c`；资产 `generic-c3-v4.4.2.bin` 1,267,456 B / SHA256 `6858F6F8874B93DCD2967336B9BA42C5979C52B70211B5EFB2FFCF51631D7996`、整包 ZIP 1,489,104 B 及两个 `.sha256`。预发布 `v4.4.2-rc1` 已于 2026-11-15 删除（GitHub Release 与远端、本地 tag 均已清理），其镜像 SHA256 仅保留在 CHANGELOG 记录中。
- 门禁：正式入口全 PASS（merge / evidence-validate / endurance / docs / manifest / zip，104.5s）；另有 `sdkconfig.diag.defaults`（未 tracked、被 `dev_workflow.py` 引用的本地诊断预设）以 `.git/info/exclude` 规避 dirty 误伤，文件本身未改动、未提交。
- 真机 P0 5/5 PASS；证据采集于同源码线预发布镜像（`2DEE4E28…`），正式镜像重编译后复跑配置 E2E（`cfg-e2e-mac-formal.log`，含 GATT 重建与 5 次重连）、命名 `BP_xxxx` 与烧写校验，全部通过。
- 未闭合（如实记录）：Windows 本机对 `BP_3AEE` 的中央链路——清缓存设备（提权 `pnputil`，8 节点归零）并重启蓝牙服务后，仍表现为连接成功、首个 GATT 读 `Unreachable`；同板刷回预发布镜像结果一致（A/B 对照），属本机栈状态而非构建回归。ERG 复跑需在干净的已绑定中央重做。
- 待办：P1 十项仍 NOT_RUN；物理按钮/LED、`BPW_xxxx` 热点实物需人工按键。`ble_config_e2e.py` 失败兜底恢复已实现（恢复失败时硬复位重连后重试一次，2026-11-14）。正式包仅 `generic-c3`，`m5stamp-c3` 按维护决定不出包（2026-11-15）。

## 发布范围与 Badcase 门禁决定（2026-11-15）

- 正式包只发 `generic-c3`：`m5stamp-c3` 无 P0 证据，按维护决定不出包；Release 正文与 `release-notes.md` 已写明范围。
- `v4.4.2-rc1` 已删除：GitHub Release（7 个资产）与远端 tag `68d8883`、本地 tag 一并清理；其镜像 SHA256 仍留在 CHANGELOG 备查。
- 新增 Badcase 门禁：`scripts/tools/badcase_gate.py` 固化 BC-01..04（HTML 引用未提交资源、文档链接指向未跟踪文件、`Test-Path … -and` 参数陷阱、`core.bare` 误置），单测 `tests/test_badcase_gate.py` 7 例；已接入 `quality_gate.py`（CI docs job）与 `pre_push_gate.py`；事故记录与流程纪律见 `docs/dev/73-badcase-gates.md`。
- 连接引导与设备名收尾：Pages 连接异常新增 `staleBond` 分类并上线；`ble-connection-help.js` 剩余 `BikePower` 旧名统一为 `BP_xxxx`（`edba9e9`）。

## 当前待办（唯一状态入口）

本节汇总当前未完成事项；下方阶段记录中的 OPEN、未修复、未提交及 NOT_RUN 保留为当时证据，不用于判断当前状态。

完整工程优先级、依赖、工作量与验收标准见 [main 卫生与升级评审](docs/dev/69-main-hygiene-and-upgrade-review.md)；本轮自动推进状态见[自动工程改进](docs/dev/70-automated-engineering-followups.md)。JSON与NimBLE适配边界、测试信号/依赖诊断已实现；门户余量改善但10%目标未闭合。SDK5.5.6与coredump栈仅隔离验证，生产仍5.5.4/1024；下方硬件事项不因软件通过而关闭。

- [x] **设备命名规则 `BP_XXXX` / 热点 `BPW_XXXX`**：BLE 名 `BP_` + BT MAC 低 2 字节 4 位 hex（实板 `BP_2622`、`BP_3AEE`）；配网热点同源改为 `BPW_` + 同一 4 位（`BPW_3AEE`），两者后缀一致便于对应同一设备。显式 `devname` 仍可覆盖 BLE 名。热点仅在长按 + 二次确认后出现，SSID 实物证据需人工按键触发。超过 100 块量产前需评估改 6 位或走生产写号。
- [x] **P0 当前镜像 5 分钟实体耐久与断开重连**（2026-11-14，Windows 侧）：`soak_5min` PASS，10 轮各 15 秒连接，扫描/连接失败 0，累计 CPS 通知 153，总判定通过；`ble_reconnect` PASS，两次独立扫描/连接/显式断开全部成功且两轮命中同一地址。串口状态机日志因 `CONFIG_LOG_DEFAULT_LEVEL_WARN=y` 未输出，未作为判据。
- [ ] **P0 `ble_cycling` 未取得**：CPS/HR/FTMS 服务与数据正常（模拟模式 240W 量级），但 FTMS 控制点写 `RequestControl` 被拒 `Insufficient Authentication`——设备端绑定在清 NVS 时已清空，Windows 侧尚未与该板配对。需先在 Windows 蓝牙设置里配对 `BP_2622`，再复跑 `tests/ble_selftest.py --profile cycling`。
- [ ] **P0 `ble_config_rw` 未闭合**：清除设备端 NVS 后 Windows 可稳定枚举 8 服务，八组读写、拒绝路径、revision 改写与恢复读取全 PASS；脚本末段"持久化后重新连接"仍报 `Could not get GATT services: Unreachable`，台账保持 FAIL（证据 `tests/logs/cfg-e2e-21e2d83-nvs-clear.log`）。
- [ ] **P1 新页面真实热点验收**：iOS/Android 操作、BLE 连续通知及配网最低堆；本轮已发现通用板串口并完成原配置/Flash私有备份，当前候选手机热点验收仍待执行。
- [ ] **P1 双下游 + 真实 CPS 上游 + WiFi 共存峰值**及手机/BINAVI 兼容矩阵。
- [ ] **P1 Service Changed 实物验收**：未确认指示跨重启范围归零的软件缺陷已修复；绑定重连后的无线发送与确认仍未取得，不能记 PASS。见[恢复设计与验证](docs/dev/65-service-changed-reboot-recovery.md)。
- [ ] **P2 Windows 断开后链路占用边界、M5 实物 LED/按键、保留 NVS 与绑定升级演练**。已定位：Windows WinRT 断开后不立即释放链路，设备保持连接态停止广播（实测 60 秒内无广播、串口复位 2.1 秒恢复；烧录 merged bin 后 `stage3_conn_test.py` 第 2 轮 3 秒窗口未发现设备，约 15–20 秒后恢复）。这是 `ble_config_rw` 记 FAIL 的唯一原因。
- [ ] **P2 双槽 NVS 实物故障验证**：断电与满分区。跨键原子提交的软件修复已完成，不再列为待实现缺陷。

## v4.4.2 当前镜像 BLE 实体验收（2026-11-14 晚）

- 镜像：`build/bikepower-c.bin` 1,201,952B，SHA256 `D89799B17937C4A244A7597F555F4D854AA257CCF9C784885D31C0FBD0537170`；自该镜像构建提交以来 `main/`、`components/`、`CMakeLists.txt`、`sdkconfig.defaults` 零改动，后续提交仅涉及测试脚本与文档。
- 台账 `tests/reports/device-acceptance-generic-c3.json`：P0 PASS=3（`serial_boot`、`soak_5min`、`ble_reconnect`）、FAIL=1（`ble_config_rw`）、NOT_RUN=1（`ble_cycling`）；P1 十项仍 NOT_RUN。
- 耐久证据 `tests/logs/soak-8c09507-win.log`：10 轮 × 15 秒，扫描失败 0、连接失败 0、累计 CPS 通知 153，总判定通过。前置失败（`soak-21e2d83-mac.log` 等 10/10 扫描失败）根因为设备处于手机连接态停止广播，同时旧脚本用 `BikePower` 精确匹配；脚本已改为 `BP_` 前缀匹配。
- 重连证据 `tests/logs/stage3-8c09507-win.log`：两轮独立扫描/连接/显式断开全通过，两轮同地址 `10:20:BA:CC:26:22`。
- 复烧复核（HEAD `732350a`，`COM205`）：镜像 1,201,952B、SHA256 `75EF47B1…EB74C9`，内含 `BIKEPOWER_GIT_SHA=732350a`；Flash `0x10000` 回读与构建产物 SHA256 全等，烧写内容与源码一致。
- 另一块板复测（`10:20:BA:CC:3A:EE`，广播名派生 `BP_3AEE`）：`soak_5min` 303 秒 9 轮、失败 0、CPS 通知 138 PASS；`ble_reconnect` 两轮独立扫描/连接/断开 PASS。`BP_2622` 板当前不在广播（未接入 USB），其本轮证据保留在此前小节。
- 未闭合：`ble_cycling` 控制点写需加密链路，Windows 未配对（`Insufficient Authentication`）；`ble_config_rw` 末段"持久化后重新连接"仍 `Unreachable`，涉及设备重启的进一步排查未继续。
- 中央侧现象备忘：清设备端 NVS 后 Windows 可枚举完整 8 服务，"缺服务/数值为 0"属中央缓存或连接类型选择问题，不是固件缺陷。

## v4.4.2 本机实板验证进展（2026-11-14）

- 本轮在 Windows 本机完成：ESP-IDF v5.5.4 工具链重建、干净 defaults 构建（`CONFIG_BT_NIMBLE_GATT_CACHING=y` 对齐 v4.4.1）、`COM198` 烧录、串口启动检查 PASS；镜像回读与 `build/bikepower-c.bin` SHA256 全等，内含 `BIKEPOWER_GIT_SHA=e937e71`。
- 固件侧诊断确认 ATT 库含 0x1800 handle=1 / 0x1801 handle=6 / 2A05 def=7 val=8；**但两极中央均为系统级 GATT 缓存视图**：macOS CoreBluetooth 对同一外设持续返回旧服务表与旧特征值（重刷后仍报旧 GitSha），Windows `bthserv` 缓存亦需管理员重启。清理缓存属人工操作，未取得前的 BLE 枚举结论不得作为固件判据。
- P0 当前状态：`serial_boot` PASS（`tests/logs/boot-v442-final.log`）；`soak_5min` PASS（macOS 作中央，`tests/logs/soak-v442-mac.log`：5 分 10 秒 17 轮连接，258 条 CPS 通知，扫描/连接失败 0）；`ble_cycling`/`ble_reconnect`/`ble_config_rw` 仍未取得 PASS 证据。
- `ble_cycling` 在 mac 上二次实测（`tests/logs/cycling-v442-mac.log`）：CPS/CPS-Feature/SensorLocation/HR/FTMS-Bike/FTMS-CP 齐全，CSC 按当前 mask 不注册（踏频由 CPS 曲柄字段承载，非缺陷），DIS 三项通过，FTMS Feature `machine=0x00004402 target=0x00000008` 通过；但写 FTMS Control Point 被拒 `GATT Protocol Error: Insufficient Encryption`。原因是 `main/ble_bikepower.c` 对控制点与配置写入使用 `BLE_GATT_CHR_F_WRITE_ENC`，macOS 侧旧配对已失效、链路未加密，属固件的正当安全约束，需重新配对而非改固件。
- `ble_config_rw`/`ble_reconnect` 依赖串口驱动的 `tests/ble_config_e2e.py` 与 `tests/stage3_conn_test.py`，需在持有 COM 口的 Windows 侧执行；同样受未加密链路限制。
- release 产物、`v4.4.2` tag、GitHub Release 均未创建（`build_all.ps1` 的 `require_device_evidence` 要求 P0 五项全 PASS）。
- 人工待办：在 macOS「系统设置 → 蓝牙」移除 BikePower 配对并关闭再开启蓝牙；Windows 以管理员重启 `bthserv`。之后即可复跑剩余三项 P0。

## v4.4.2 候选发版验证（2026-11-13）

- 仅generic-c3候选，版本/修复版本4.4.2；生产IDF5.5.4/schema14/原资源限制保持，不覆盖v4.4.1、不创建正式tag/Release。
- 本轮严格软件143PASS/2工作区WARN/0FAIL、领域6250断言、82Node、全部19浏览器入口通过；10分钟核心mock/host耐久601.2秒47循环通过。首轮4处文档版本格式失败已修正，旧日志保留。
- 本轮生产配置候选构建通过，虚拟协议26PASS/1SC未取得。旧镜像PASS不套到提交后镜像；提交后需重建并单独验证精确Git身份。
- 通用实板身份已核验，八组配置/DIS及完整4MiB Flash为本地私有备份；新旧分区表一致。实板烧录、当前镜像实体验收与人工手机/发布确认尚未完成。

## Pages 手动下载与进度（2026-11-13）

- 当前行为替代下方历史预下载方案：打开页面、重载版本索引、切换版本不下载固件；用户点击下载后才启动，校验通过再连接串口。
- 下载卡片与向导共享真实字节进度条，校验保持不确定状态；支持取消/手动重试，切版本取消旧请求，不自动新下载。100%下载不记刷写成功，缓存失效必须手动重下。
- ready-only生产门禁阻止未准备时选串口/隐式下载；固件、NVS、SDK、vendor及实体待验边界不变，未刷写真机。
- 本轮45会话/82单元、19浏览器入口、17打包及结构/30操作覆盖通过；下载0/部分字节/100%与校验分离，取消重试和缓存失效手动门禁已验证。离线派生样式一致，不把交互改善当成真实下载提速。

## 配网页固定入口与断线恢复（2026-11-13）

- Captive探测跳转固定设备IP，已知系统检测域名下先规范入口再发API；前端中文恢复提示、只读2/4/8秒有限重试及手动重连，断线草稿保持，不自动重发保存或延长会话，实际输出待确认。
- 实际重定向处理函数sanitizer与新浏览器专项通过，19个全套浏览器入口通过；143严格软件PASS/2工作区WARN/0FAIL、领域6250断言、IDF5.5.4双板构建通过。当前候选虚拟26PASS/1SC未取得；手机生产/演示0像素差异，资源111748字节、预算保持。
- 修改在固件内嵌配网页，不因Pages更新自动升级已安装设备。当前4.4.1/SDK/BLE/NVS/资源配置不变，不刷实物、不给新Release；vivo自动登录/普通浏览器/移动数据切换/锁屏及真实WiFi峰值仍需实体验收。第一次旧检测入口未跳转、分项体积超限及依赖/派生文件/Git身份失败原记录保留。

## Pages 预下载与刷写引导（2026-11-13）

- 桌面支持环境读取版本后后台预下载当前固件，单份10分钟内存缓存；版本/路径/大小/SHA256去重与失效，切版本取消旧下载，失败仅用户主动刷写时重试。手机只读页不预下载，任何预下载均不连接或写入设备。
- 刷写前复校验并复制安装清单；实时状态来自串口会话与安装组件可见DOM，重开/回退不再丢失活动阶段。失败、取消、释放保留结果；未知/100%/收尾不记成功，仍需真实完成并释放资源。
- 41会话/78Node单元、18浏览器入口、安装DOM专项、17打包及结构/30操作覆盖通过；完整回归使用干净主线加本轮六文件隔离副本，最终标题和版本保留另复验专项。其他正在进行的门户未提交修改保持原状，不混提。
- 仅网页会话、引导、测试和记录变化；实体Mac串口/刷写真机NOT_RUN，固件/SDK/NVS/版本与正式发行边界保持。

## Pages 首页支持平台说明（2026-11-13）

- 手机头部简介下方与桌面首页同步展示 Zwift、MyWhoosh、顽鹿、骑鬥原始官方 Logo；手机两列、宽屏四列，同源资源、官网链接和键盘焦点保持，未添加重复教程或 FAQ。
- 兼容名单来自维护者；说明功能以平台/设备模式为准，保留骑鬥独立心率带边界，明确非官方认证或合作，素材来源见 `tools/web/platform-logos/SOURCES.md`。
- 新专项24组通过（线上18/离线6、双主题、320–1280px、图像成功加载、触控区域、焦点及无溢出）；17打包/73单元/18浏览器入口通过，原手机演示0像素差异，离线手册一致性、BLE Monitor与30项操作覆盖通过。
- 仅 Pages/派生手册/测试及相关记录变更；生产固件、SDK、BLE、NVS和版本不变，实体设备不参与本轮验证。

## 三链路测试计时修正与最终验证

- 正式harness已改为设备uptime观察窗与宿主deadline分离；停钟、回退、重启、挂起、取消及缺帧12项回归通过，不降低80%逐路帧数、来源转发/控制隔离与恢复断言。
- 候选实际60秒设备窗口两路59/59帧，75秒上游掉线恢复与原配置重启回读通过，9项PASS；原宿主计时FAIL保留为修复前证据，不代表实体缺陷。新增`multi`入口并接入Ubuntu/macOS CI。
- 完整clean提交、双板、协议/GDB与远端结果在本轮交付记录分列；SC无线ACK和所有实物待办不关闭，生产SDK/栈/版本不变。

## 自动工程改进（2026-11-12）

- 受限JSON校验、失败输出保持、整数/LED/地址缩窄与深度边界已加固；固定seed、截断及ASan/UBSan回归通过，原6250领域断言保持。
- 固定JS压缩器与许可证/构建依赖已登记，内联111911→106831字节；17浏览器入口保持，剩余5809字节（5.16%），未达到建议10%。
- NimBLE私有ABI集中adapter，系统/应用指示竞争策略保持；通用/M5当前SDK构建通过。新增只读依赖doctor、测试进程信号前置/有界回收、真实镜像SDK身份及私有panic取证入口。
- 5.5.6独立构建与虚拟协议通过，SC仍NOT_OBTAINED；新SDK默认连接事件延后及私有GATT实现有变化，不凭PASS升级生产。1024/1536/2048均取得本机虚拟panic dump CRC/ELF/符号化；实物和其他panic情境未验。
- 未刷实体板、未切生产SDK/栈、未发Release/tag。统一test registry、遥测扩展/供应链和产品增强仍待后续切片；最终提交身份、完整回归与剩余项见[实施记录](docs/dev/70-automated-engineering-followups.md)。

## main 卫生与工程评审（2026-11-12）

- 已快进同步最新main、备份后清理全部非main分支；仅删除明确构建缓存/临时文件，保留配置、历史证据和设计素材。
- 工具修复 `91a5946` 已推送；生成器防源文件/链接误覆盖、Git重命名审计与门禁接线完成，文档安全/架构/分区/发行状态矫正。
- 软件 strict136 PASS/2工作区WARN/0FAIL、领域6250断言、Pages73单元/17浏览器入口及独立generic构建通过。macOS实际C3虚拟回归已补测，SC指示仍OPEN1；首次信号继承造成退出超时的FAIL保留，不改变实体待验项。
- [18项排序待办与系统工程评审](docs/dev/69-main-hygiene-and-upgrade-review.md) 已整理，新特性/SDK升级/大规模重构仅评估，本轮不刷实体设备或发布固件。

## v4.4.1 发行状态（2026-11-11）

- [正式 Release v4.4.1](https://github.com/MengEn-Ink/bikepower-c/releases/tag/v4.4.1) 已发布，仅 generic-c3；包含显式模拟默认、功率/踏频/心率全开和配网页移动缩放修复。
- Release 中的历史探针与软件结果仅对应发行时的镜像；真实踩踏、5分钟实体耐久、三链路/WiFi峰值及 Service Changed 无线确认仍以顶部未完成事项为准。
- 之后的 Pages 连接指引、刷写生命周期与逐版本说明不等于再次发布固件，不把当前 main 自动等同于 Release tag 的镜像。

## Pages 逐版本升级说明（2026-11-11）

- 新增7个可刷写正式版本的功能/修复/改进/升级注意分类，按钮上方直接展示；完整Release原文保留，标签CHANGELOG补充旧版来源，网页变更不冒充固件新增。
- 17打包/73单元/17浏览器入口通过；提交`2407b9a`完整CI和Pages部署success，线上七版分类/完整原文与来源catalog一致。Mac内置浏览器逐个点击七版并回到v4.4.1，原文和排版核对通过；记录见[逐版本说明](docs/dev/68-pages-firmware-release-notes.md)。未重新发布或烧录固件，实体串口待验边界保持。

## Pages 刷写稳定性（2026-11-11）

- 已补选串口后的阶段/字节反馈、准备取消、open/close超时隔离、刷新中断提醒与活动窄窗弹窗可见；锁定同源ESP Web Tools，未修改刷写内核、固件或NVS范围。
- 本地73单元及16浏览器入口通过，手机演示0像素差异；最终网页提交`6ec28c6`完整CI与Pages部署success，线上29资源与提交内容一致，Mac内置浏览器按钮及错误槽位显示核对通过。实体Mac选中后链路证据未取得、不做烧录；见[刷写稳定性](docs/dev/67-pages-flash-stability.md)。

## Pages 蓝牙连接异常指引（2026-11-11）

- 已更新连接门/监控/比对/通知检查与刷写后衔接，统一15类异常和低风险恢复步骤。通用建链失败不冒称占用或缓存；刚全量刷机或明确绑定丢失时定向解除旧BikePower配对。
- 分类21、npm68单元、16浏览器入口及打包/文档/版本门禁通过，手机演示0像素差异；Python Playwright CI安装前置与旧移动测试定位已修复。
- 网页提交`400d425`的完整CI和正式Pages部署均success；线上三核心资源与源码一致，深浅主题分类/定向步骤/15类手册入口通过隔离浏览器检查。固件/MAC/设备配置未改，未重新做实体BLE验收；详见[异常恢复说明](docs/dev/66-pages-connection-recovery.md)。

## Service Changed 重启恢复（2026-11-10）

- 已复现并修复布局已落盘、指示未确认时再次启动的范围归零；无待确认订阅不触发更新，系统入口写入失败锁存时阻止首次广播。
- 实际 IDF 编码与启动顺序 ASan/UBSan、多 peer/48 条满容量及故障回归通过，最终严格门禁 132 PASS / 2 工作区 WARN / 0 FAIL、领域 6,249 断言，双板生产构建通过；代码与必要回归 `17c340e`、设备测试工具 `2e16b49` 已推送。无线绑定重连/确认与 Windows 链路占用仍为 NOT_RUN，见[验证记录](docs/dev/65-service-changed-reboot-recovery.md)。

## 草稿恢复与错误定位（2026-11-09）

- 已完成具体首错误定位与整页撤销；定位保持运动/来源/心率/机器人草稿，恢复最新设备确认配置，取消失败保留草稿。统一校验和字段赋值，保持原资源限额。
- 补齐 CI 中折叠来源的真实操作，修复未入库本地截图链接；专项接入 quality、operation 和 Pages 浏览器入口。最终证据见[验证报告](docs/dev/64-portal-draft-recovery-validation.md)。
- 全量严格软件门禁 132 PASS / 2 工作区 WARN / 0 FAIL，主机 6249 断言；15 浏览器入口和双板生产构建通过，手机演示 0 像素差异。内联 111,911 字节，原预算剩余 729 字节；页面与测试批已分别推送 `1bc2d47`、`0185a16`。设备验收 NOT_RUN。

## 核心数值与渐进配置（2026-11-09，阶段记录）

- 新设备沿用骑行、模拟输出、固定功率和随动心率默认值；页面先展示功率、踏频与心率开关。心率模式、来源/机器人、广播兼容和运行详情按需展开，摘要显示已选状态；已有跑步、机器人、功率计和固定心率配置正常恢复，不因打开页面被重置。展开不提交，收起保留草稿。
- 顶部体重、FTP 与阈值心率固定；五项目标与右侧 `±浮动` 同栏、下方全宽滑杆，数字至少 44px。配速保留分钟/秒、两位秒与原换算；机器人六档滑杆联动 W/kg、整数功率和 FTP。图标主题、具体错误、忙态/结束禁用、失败保留、扫描焦点与无效配速处理同步。
- 默认与已有配置恢复、首屏核心控件、键盘开合、五项同栏/保存换算、双主题四宽、鼠标/键盘/合成触屏及原保存/桥接/跑步流程验证通过。手机演示与生产页原始及排除抗锯齿后均为 0 像素差异，四份派生来源同步。
- 最终内联 111,588 字节：HTML 21,332、CSS 24,455、JS 65,802；原 21/24/65 KiB、110 KiB 总预算保持。无新增库或设备缓冲区，网页体积不能作为设备堆实测。
- 页面功能、测试工具、文档三批已提交推送；该阶段构建、烧录、实体手机与真机 `NOT_RUN`。基线 `10fd062` CI 失败导致 Pages 跳过部署，本轮修复后以最终部署证据为准。固件版本保持 v4.4.0；见[阶段设计与验证](docs/dev/62-portal-progressive-configuration.md)。

## 配置页视觉与双主题（2026-11-09，已合入 Pages）

- 已按批准设计优化独立桌面摘要与手机输入层级，并加入深浅主题、系统首次跟随和浏览器持久化；storage 不可用时降级为当前页选择，设备配置与 schema14 保持。
- 双主题四宽布局、文字对比度、键盘、主题刷新、草稿隔离及保存/桥接/跑步浏览器回归通过；派生离线演示同步，手机同视口截图为 0 像素差异。
- CSS 内联压缩器保留状态类名与后代伪类语义；内联总量 96,925 字节，比原版增加 2,397 字节，仍在原预算内。详见 [设计与验证](docs/dev/53-device-configuration-design.md)。
- 页面功能经 PR #15 合入 `main`（`cd1f042`），CI 与正式 GitHub Pages 部署通过，工作分支已清理；真机验收 NOT_RUN，未烧录或发布新固件。

## v4.4.0 已发布（仅 generic-c3，2026-11-09）

本轮有效建议实施：测试契约、开发/发行工具、网页故障路径和 BLE 控制
生命周期已完成最小修复。软件 strict 130 PASS/2 工作区 WARN/0 FAIL，
Pages 47 项单元及 11 个浏览器入口、双板生产构建通过。通用板候选
骑行、跑步四阶段、配置重启、控制点退订和遥测双次重连复测通过；
遥测 E2E 新增有界等待缓存就绪及三项主机回归，正式判据保持严格。
60 秒耐久第三轮部分路只有 59 帧，首轮帧数门禁未通过。
最终 HEAD 的完整门禁、62 秒窗口复测、配置恢复、
精确镜像和 CI 分别在本地 `tests/reports/effective-followups-20261109/`
报告登记，不能把候选或历史结果当作最终身份验收。版本保持 v4.4.0，
不创建 tag/Release；M5 RMT 因无目标实物保留独立待验证工作区，
不纳入本轮 main 合并。

分支 CI 首轮 Linux/macOS 虚拟板与文档通过，Ubuntu 主机编译因
strnlen 的 POSIX 声明缺失失败。已在测试 Makefile 统一 CPPFLAGS；
严格声明下全套主机测试与协议向量通过，最终 Git 的 CI 与实物回归
仍以本轮报告为准。

- tag `v4.4.0` 与 GitHub Release 已创建；v4.3.3 保留不覆盖，M5Stamp C3 未发布。
- 发行镜像：merged `generic-c3-v4.4.0.bin` 1231552 字节，SHA256 `0f325f0308810c441b0a8ba2d3a9ed31c46eff4cd8ca822b38888216a6aa8080`；应用区 1166016 字节，SHA256 `2111963ba7e85832a2eb1e0235bf0912e3b0ee5cd9cf4ac73d142468be7696f4`。
- 发版前最后一项修复：布局变更重建死锁（宽限 1.5s 后主动断开），提交 `4d4935e`；收尾报告 `a13411c`。COM205 配置端到端 13 项全 PASS、三轮重连广播恢复、CPS 10 秒 10 帧。

### 发布当时待办（历史 OPEN，当前状态见顶部）

- [ ] **P0 真实踩踏 `ble_cycling`**：需人工上车踩功率计/CPS 产生非零功率与踏频，验证 CPS 帧非零、踏频随功率输出、FTMS 控制响应；当前仅静止零值帧。
- [ ] **P0 实体 `soak_5min`**：真实骑行连续 5 分钟，监听断开/重连/广播恢复与堆余量；本轮用三轮重连 + 600 秒 host 耐久替代，不等价。
- [ ] **P1 真实双下游 + 真实 CPS 上游 + WiFi 共存峰值**：当前上游为虚拟/单下游实体组合，未做三链路实体并发与共存内存峰值。
- [ ] **P1 SC indication NOT_OBTAINED**：客户端连接内订阅 0x2a05 收不到指示；需在 NVS 绑定 + 重连场景复测，仍未取得则记录为已知边界，不为发布改 PASS。
- [ ] **P1 手机/BINAVI 矩阵**：Android/iOS 码表与 BINAVI 通过功率连接取踏频的完整链路，未在本镜像执行。
- [ ] **P2 物理按键/LED 灯效、macOS 实体、跑步 RSC/FTMS 真机**：人工项，未执行。
- [ ] **P2 版本升级路径复核**：从 v4.3.3 仅刷 0x10000 保留 NVS/绑定的升级演练，未在新镜像上做完整回归。

> 上述项目标记为 OPEN 而非缺陷；P0 两项属实机人工验证，不影响 v4.4.0 已发布的软件版本，但不得在后续文档中冒称已通过。

## v4.4.0 发版过程（历史，发布前记录）

- 用户已批准三组小修及正式发行，明确 v4.4.0 / 仅通用ESP32-C3；不覆盖v4.3.3，不发布M5Stamp，不新增上游控制。
- R1停止先取通知生命周期锁，超时完整保持原运行态；Host stop失败锁存未就绪，app_main清理失败不重新初始化。生产函数ASan/UBSan异常专项通过。
- R2 ZIP内部size/SHA256/CRC、重复条目及内部manifest精确前置映射已修；四新负例和原发行样例通过。
- R3正式兼容性23 Node及浏览器通过；配置单轮及同进程两轮通过。十分钟同进程耐久600.6秒/47轮及3次周期host通过，末尾关闭配网后保存/续期拒绝通过；只证明mock HTTP+host。
- 完整55次专项首轮53 PASS/2 FAIL：版本文档未同步的常量检查修正后299/0；门户续期toast断言首跑FAIL，原断言三宽复跑通过，首失败保留，稳定性仍需对照。
- 新候选真实NimBLE三链路9项通过（两下游各53帧、上游掉线恢复、原八组恢复/reset），不代替射频/WiFi验收。
- 新独立候选Windows IDF5.5.4构建成功，应用1165856字节；候选SHA256 `b30c06371ebd403c2a7f500cf02ac8aaad8ab5b6c5c008e567c904f66adbfbeb`（精确值由构建产物核对）。版本/用户手册已同步。仍非最终提交发行镜像；COM205已仅刷此候选应用，独立verify digest matched、20秒ROM启动无致命异常通过。
- COM205刷前及新候选WinRT uncached整表发现均报E_UNEXPECTED，ROM复位仍未恢复，定向发现Unreachable；没有有效八组/持续通知验收，不清配对。ROM NVS刷前/刷后各双读24KiB一致，65有效记录CRC通过、受保护配置/身份/原密钥保持。严格P0未通过前不创建Release。
- Pages47项Node、DOM/遥测及11入口浏览器全PASS；门户独立闲置三宽PASS；严格docs79PASS/2工作区WARN/0FAIL。原安全/跑步虚拟PASS/OPEN1，SC仍NOT_OBTAINED。
- 代码已分三批提交推送：5bbb374（生产三链路/停止）、deca711（发布/测试）、5b11f0f（文档）。5b11f0f隔离clean项目构建1165856字节，app SHA256 `7d078fea51f03a30e4f3688cf20dabade5048dd8d679d334eb6f05e0e542510a`；精确镜像三链路9PASS、原安全/跑步PASS/OPEN1。
- 最终5b11f0f远端CI success（docs/quick/Ubuntu与macOS虚拟板）；Pages部署skipped。候选包存在，正式实体P0仍缺，不tag/Release，v4.3.3保持。
- COM205已回退此前确认正常的三链路app `070cf289…38e7a`，应用区verify digest matched、20秒ROM启动通过。回退后NVS双读一致，64有效记录CRC通过；仅PHY校准分块/索引变化，用户配置/身份/原密钥保持，不冒称全字节不变。
- 合并固件从0x0写入会覆盖NVS填充区，即使不勾整片擦除亦不能保留配置。候选包含开发者应用区版本，必须确认原分区、备份，仅写0x10000并校验；普通用户暂不升级。[最终收尾报告](docs/dev/52-release-440-closeout.md)。
- 构建依赖IDF显示dirty，已核对大部分为可执行模式变化；剩余文本改动在未参与本构建的示例/RIOT路径。不会清理共享IDF，最终报告保留依赖状态，不声称官方完全clean工具链。
- 以下旧阶段保留各自镜像/时间的结果；不把其未发布、未修或PASS状态当成本次最终结论。

## 发版前复核（历史审查：只验证，未修改生产代码或发布）

- 用户最新确认桥接正常；仅记录当前场景的用户反馈，不扩展成全部设备矩阵/时长/WiFi验收。
- 独立Windows IDF5.5.4构建通过（app1165744字节）；完整专项首轮50/54通过，门户两项IDF路径补齐后通过，兼容性两个旧夹具原入口仍FAIL，内存补齐真实连接前置后验证通过。正式full/strict整条尚不能宣称全绿。
- Pages47项Node及11入口浏览器全PASS；新独立镜像实际NimBLE三链路9项PASS、原安全/跑步PASS/OPEN1，SC仍NOT_OBTAINED。docs strict79/2WARN/0FAIL、版本6文件0不一致。
- 新生产失败注入复现BLE停止锁超时：返回false却ready仍true，通知定时器已删除、上游先停止，待修。发布ZIP故障注入复现包内固件不同而门禁放行，需内容/重复项/CRC核验。
- 10分钟mock耐久尝试在14.3秒/1循环后因重复使用fresh-default前置失败，closing亦未重置；不算耐久PASS。仅提出修复建议，原脚本未改。
- 建议先修stop回滚、ZIP内容门禁和测试前置，再按确定板型/版本提交、干净构建及精确证据收尾。服务拆分/新控制功能延后，无本轮刷机/commit/push/tag/Release。
- [完整问题清单与证据](docs/dev/51-pre-release-project-review.md)。

## BLE三链路候选（已实现，实体完整验收待补，未发布）

- 用户批准2个下游+1个上游；COM206不在线，经确认改用COM205。基线92e2ffd，现有配置/绑定保留，不新增上游控制。
- 固定双客户端槽、独立订阅/响应FIFO/代次、FTMS单控制者、配置事务所有者和布局保存冻结已实现；总连接3/活动6/绑定4/持久CCCD48。
- 数据与响应发送改为Host队列串行，检查真实每连接indication在途状态，避免与系统Service Changed竞争；固定IDF5.5.4私有头耦合，升级需复核。同步busy不误标失败，控制响应不增加运动通知频率。
- Windows IDF5.5.4最终构建通过，app1165744字节，SHA256 `070cf289b758ecc013bbbdb5758411a814d8998c923024e68d75861121538e7a`；相关离线13入口全通过，领域6246/0、常量299/0，双连接遥测和系统indication竞争host增强通过。
- 最终实际NimBLE虚拟三链路9项通过：两下游各53帧、双在线布局保存拒绝、两下游在线时上游掉线恢复及251W转发、原配置恢复/reset。原安全/八组/跑步回归通过，SC indication仍NOT_OBTAINED，不算PASS；虚拟PrivacyMode/RSSI/IRK限制保留。
- 首轮重建后未sync调用Host崩溃已修复，失败证据保留；虚拟写负例收紧ATT错误码，清理错误分开记录。测试夹具/Werror/镜像生成时序失败均修正后复跑，不放宽生产断言。
- COM205最终候选仅刷应用区并独立verify digest matched；启动20秒无致命异常，CPS/内存遥测各60帧，单下游最低堆151948字节，八组/身份保持且第一连接仍广播。最终NVS双读/CRC通过，配置/身份/原密钥保持，仅CPS及遥测CCCD更新；没有全Flash备份。Windows文档门禁79/2WARN/0FAIL。
- 实体两个独立下游+真实功率计、目标手机/BINAVI、WiFi共存峰值与长时耐久未验，不能用一个Windows中心端或虚拟PASS替代。本轮不commit/push/tag/Release，源码原地保留。
- [实现、精确证据与未验边界](docs/dev/50-ble-multi-client.md)。

## 配网页闲置续期与结束页（2026-11-08，仅本地）

- [x] 复用原renew：可信点击/编辑/触摸/滚动/键盘操作重置300秒，连续约每秒合并并保留尾部；轮询/动画/程序滚动/空闲鼠标/visibility恢复不续期。最后30秒固定提醒，草稿不自动提交且不阻止关闭。
- [x] 设备到期锁内冻结续期，留5秒结束提示窗口再走原done/radio_ctrl；配置接收期间过期则不提交。统一全屏结束页，已确认结束与断网待确认分开，停止续期/轮询并禁用编辑。
- [x] 生产portal runtime/faults+cJSON ASan/UBSan通过；真实Chrome三宽闲置专项含旧轮询/后台/键盘触摸/断网重查通过；原异常/桥接及HTTP回归通过。配置一致性299/0，文档79通过/2工作区警告/0失败。
- [x] Windows原生IDF5.5.4最终generic构建通过，app1161456字节、内联94460字节；WARN/原4MB分区保持。此前默认踏频随功率修改保留，schema与版本不变；生成演示与离线手册同步。
- [x] 已提交 `b1a2337` 并推送；门禁领域6246/0、门户C回归、常量299/0、文档79通过/2工作区警告/0失败。
- [x] 已烧录 COM205（app 1161456 字节，哈希校验通过），启动无panic；只读扫描确认 `BikePower` 广播为 CPS/HRS/FTMS、无 CSC。
- [ ] 手机热点/WebView、实物WiFi退出与BLE连续性、长时耐久、Safari及完整Pages动画矩阵未验，不把mock或前轮码表PASS当新镜像实物验收。
- 结果及精确边界：`tests/reports/portal-idle-20261108/result.md`。独立cadence-default-firmware目录已增量更新为本次候选，不再对应前轮镜像哈希；历史报告保留。

## 踏频随功率默认开启（2026-11-08，本地源码）

- 用户要求设为默认值，新增领域常量 `BROADCAST_MASK_DEFAULT=15`，新建配置、引擎与BLE初始化、空掩码回退统一使用；`BROADCAST_FIELD_ALL=7` 数据位语义与schema14保持。
- 已保存mask7/手动关闭兼容位、已知旧schema迁移保留原值，不强制迁移已有设备。新建及缺省掩码JSON采用15；历史v8补默认仍为7。功率/踏频数据和心率开关保留，默认骑行不注册独立CSC，用户可关闭选项恢复CSC，跑步RSC不受影响。
- [x] 原默认回归RED四项失败保留；最终领域6246/0，桥接/主备/遥测通过，生产默认服务与通知ASan/UBSan、标准协议、HTTP默认15及手动7/15保存通过，常量一致性299/0。
- [x] Windows原生ESP-IDF5.5.4独立generic-c3构建通过，app1153312字节，WARN与原分区保持。本轮不烧录、不清配对、不改版本、不发布；现场已手动启用的设备无需再次写配置。
- 手册和技术参考同步，手机演示/离线手册由生成器更新默认fixture；首次文档门禁发现该fixture漂移保留，最终文档79通过/2工作区警告/0失败。完整虚拟板、实物刷写、码表新镜像、双板发行和远端CI未执行；报告 `tests/reports/cadence-default-20261108/result.md`。

## BINAVI 功率优先配置结项（2026-11-08）

- 最新码表日志目标先以 `cbsc` 建链、完成 CSC 发现后转 `cad`，之后才进入功率搜索；本次无目标 `pwr` 建链。固件 CPS 已排在主广播 UUID 第一位，不能靠排序保证第三方码表角色优先级。
- 用户明确不需要独立踏频连接，选择功率连接同时带踏频；通过手机配网页开启现有 bit3“踏频随功率”。独立重启回读只见 Core[14] `07→0f` 一字节变化，其余八组字节保持；CPS/HRS/FTMS 保留，独立 CSC 从 GATT 与广播移除。
- [x] 电脑 CPS 20 秒/20 帧功率 245–263 W、曲柄解码踏频 84.05–93.02 rpm；采样前后配置保持，连接释放，复位后抓到 20 条功率广播且无 CSC。
- [x] 用户码表功率最终反馈“可以了，功率正常了”；码表踏频连续显示及长时稳定未单独确认，不迁移电脑结果。
- Windows 配置 Control CCCD 拒绝 ATT0x1B、部分 GATT Unreachable 原失败保留；独立回读确认失败没有改配置，未清配对或蓝牙设置放行。未刷固件、改默认值、提交或发布；证据和边界见 `tests/reports/binavi-power-discovery-20261108/result.md`（本地忽略目录）。

## Pages 连接失败根因与 COM205 实连验收（2026-11-08 晚）

- 根因闭合：板端 NVS 只读解析显示 `nimble_bond` 仅有 `local_irk_1`、无 `peer_sec_`/`our_sec_`，而电脑侧 `is_paired=true`，即**单边绑定**；电脑拿旧密钥发起加密恢复，板端无记录回 0x06，Windows 随即 HCI Disconnect。
- 修复动作（仅针对该设备）：`_bt_unpair.ps1` 解除电脑侧记录（`Unpaired`）→ 系统 `PairAsync` Default/None 两次 Failed → 改用 `_bt_pair_custom.py`（ConfirmOnly + ProtectionLevel NONE）成功 `status=0 protection=1`。
- 配对 HCI 对照：handle 3585，`Encryption Change status=0 enabled=1`，`EventsLost=0/BuffersLost=0`；摘要 `tests/reports/pages-pair-com205-safe.json`。
- 板端持久化：配对后（经硬复位）回读 NVS，`nimble_bond` 由 2 条增至 12 条，新增 `our_sec_1`(88B)、`peer_sec_1`(88B)、`rpa_rec_1`、`csfc_sec_1`、`cccd_sec_1`，复位后仍在。
- [x] 复位后免配对复连（WinRT/bleak）：9 个服务、DIS 序列号 `BP-1020BACC3AEC`、CPS 连续 10 帧通知。
- [x] 正式页面验收：公网 `#/monitor` 选择器显示「BikePower · 已配对」，17:04:23 建链、17:04:26 枚举 7 服务、17:04:27 订阅 CPS/HR/CSC/FTMS，实时功率 282→244→245 W、样本 30→71、通知间隔 0.6 s；DIS 可选信息缺失如实提示，未冒充完整成功。截图 `tests/reports/pages-com205-live-20261108.png`。
- [ ] 新边界（未修）：GATT 客户端断开后 Windows 仍保持链路（`connection_status=Connected`），板端不广播，选择器看不到设备；复位板子后才恢复。是否在页面/手册给出「断开后稍候或复位设备」提示待定，本轮未改代码。
- 未刷固件、未写配置、未改系统蓝牙设置；原始 NVS 与 ETW 留私有诊断，不外发。

## Pages 后续连接失败调查（2026-11-08）

- 用户确认独立Chrome、COM205、无其他连接；截图显示建链后立即断开，DIS/枚举异常不能证明缺少运动服务。
- [x] 生产页面故障RED复现后修复误判、实际connected/取消核验、单设备握手复用、超时迟到隔离、失败/断连监听器释放；已知页面主动断开记录原因。
- [x] 本次完整11入口浏览器矩阵、47单元、15站点、13配置异常回归、静态契约与离线手册一致性通过；行尾夹具首失败保留，兼容CRLF后原断言通过。
- [x] 原生Chrome本地候选连续真实CPS/CSC约9分钟、539样本；核对为COM198同名板，非COM205，不迁移验收；已主动释放，无配置/绑定/固件变更。
- [ ] COM205用户现场立即断开发起方/根因、定向真实通知验收仍未闭合；USB在线但无复位串口空日志，短时事件采集无有效建链事件，不能据此归因。10秒定向扫描未见COM205，只见COM198同名板；不改模式或复位找回广播。
- 详见[Pages更新](docs/dev/41-pages-layout-refresh.md)。页面补丁已提交 `907579a` 并立即push，正常pre-push六项通过；本次CI/部署待核验，不改固件或清配对放行。

## 手机 BLE 中心端真机验收（2026-11-08，v4.3.3）

- 场景纠正：COM205 的真实使用场景是**手机作为 BLE 中心设备**；Windows WinRT 栈的 GATT 缓存残留定性为验证环境客户端行为，不属用户场景，不作为发布门禁。发版已按此结论完成：tag `v4.3.3` → `118c726`，Release 四个资产齐全，Pages 已显示 v4.3.3。
- [x] 手机端（华为 ABR-AL60 / Android 12）实测验收对象 **10:20:BA:CE:4F:6E**，DIS 串号 `BP-1020BACE4F6C`、固件 `generic-c3-v4.3.3`；Meta 12 字节 `010eff0f0100000030000000`（protocol=1 schema=14 mask=ff caps=0f max_len=48）。
- [x] 免重配对直连 PASS：bondState 前后均 12，`connectGatt(autoConnect=false)` status=0 state=2，未 createBond、无配对弹窗。
- [x] 八组读写 PASS：基线八组逐字节一致；改名事务 result=00 读回 `010a42696b65506f77657254`；恢复事务全量写回 result=00。
- [x] 服务表重建后免配对重连 PASS：COMMIT `restart_flags=01`(RESTART_GATT)，断连重连 bondState 仍 12，重新发现 9 个服务 UUID 与重建前一致，配置可读写。
- [ ] **SC indication 手机端未捕获（FAIL，如实保留）**：四次订阅窗口 CCCD 写 status=0，`onCharacteristicChanged(2a05)` 事件数 0。固件 `app_main.c:571` 只在 conn==0 重建服务表，NimBLE SC 自动指示窗口早于客户端写 CCCD，属指示通道时序问题；`restart_flags` 上报与重连服务发现均正常，不影响配置与免配对重连功能。后续版本可考虑断连前主动先发 SC。
- [x] 原配置恢复与重启持久化 PASS：恢复事务八组 8/8 match，`esptool run` 仅硬复位后手机重连八组逐字节等于基线、9 服务、bondState=12。测试中曾因脚本 revision 偏移解析错误被设备以 STALE_REVISION=0x04 拒绝，反证 stale-revision 防护有效。
- [ ] 10:20:BA:CC:3A:EE（COM205 板）本轮不在 USB 枚举、手机扫描未见广播，未纳入本轮手机验收；上表 COM205 真机条目依据发版期 Windows 侧证据，不迁移为手机端结论。
- 证据：`tests/reports/release-4.3.3-phone/phone-ble-center-acceptance.{md,json}`、`gatt-result-raw.log`；独立产物审计 `tests/reports/release-audit/release-v4.3.3-audit.{md,json}`。

## Pages 蓝牙与刷机弹窗修复（2026-11-08）

- [x] 真实Chrome复现实测暂停状态导致连接被静默拦截；监控页可见说明与显式恢复入口，取消/权限拒绝/连接失败直接反馈，保留跨标签暂停与手动重连规则。
- [x] 真实ESP Web Tools10.4.0中文DOM适配，成功终态后自动关闭，串口释放后才完成引导；关闭/错误/写入100%/收尾中不冒充成功。双主题新专项、原失败与取消专项、47项单元与15项站点打包通过。
- [x] 实际原生Chrome蓝牙选择器可打开并发现BikePower；取消授权，无设备配置/绑定/固件写入。
- [x] 完整Pages10个浏览器入口全PASS，双主题/多宽度/手机原严格触屏与0像素差异均通过，最后观察器清理改动专项复验通过。
- 用户已批准提交与部署；Pages源码与回归已提交 `f491262` 并推送，当前远端CI/Pages待本次结果核验。真实GATT通知/USB完整烧录/Mac/Safari未在本轮验收，模拟通知不代替实物。

## 本地虚拟开发板验证（独立于真机发行）

- [x] Windows 原生 IDF5.5.4 + 同机 WSL2 ESP Emulator0.51.0/Bumble0.0.219 跑通，无真实串口或蓝牙适配器。九项辅助控制器拒绝单测通过，GDB app_main断点/栈/PC-SP/单步通过。
- [x] dirty候选完整安全+跑步虚拟回归通过（一次50.062秒）；已提交4ecf069基线独立完整回归通过。后续收尾加固复跑含原配置reset回读通过；异常/取消注入均整体FAIL且恢复与reset回读PASS，失败原报告保留。
- [x] setup/doctor/build/test/debug入口、完整Python版本锁、archive SHA和独立报告已实现。UART精确刷写回读只覆盖0x10000起4 KiB，完整4 MiB镜像用于运行，不冒称全Flash重刷。
- [ ] 新工具提交级构建、远端CI待完成；macOS Apple Silicon未实机验证，Intel Mac无固定原生包。运行边界见[本地虚拟开发板](docs/dev/48-local-virtual-board.md)。
- [ ] 虚拟Host/HCI模型不证明AES-CCM射频、隐私解析、Windows/手机缓存、跨表SC落盘/发送/确认、实体掉电、电气灯效、WiFi共存或目标App；下列真机发行阻断保持。本轮不操作真实设备，不提交旧生产修复，不tag/Release。

## 最新结论：#13通过，#14主流程通过但恢复失败，发行继续阻断

- [x] （2026-11-08 第二轮，独立QC）离线 full 与真实浏览器闭合：Host 6237/0、传输 py3.11 8/8、web-flash node 46/46、冻结快照 session/portal ASan PASS、真实 600.4s/48 cycle mock；真实浏览器 9 node + 2 python 门户用例在系统 Chrome 156.0.8078.80 下全 PASS（锁 CfT v1248 下载阻断，未用旧版冒充，断言零改动）。硬A侧执行方上报新 prod CCFD 完整 E2E 恢复 + 独立 restart PASS。
- [ ] 设备五轮控制（5×60）耐久正在修当前 UUID/旧 test 期待；SC 直连诊断子项已 PASS（state 0→14、两次 NimBLE 头、14 EDONE + gap 960=ACK，已 QC）但生产最终门禁待；#14 生产最终门禁、#16 干净构建精确 flash 读回/严格 P0、远端 CI、新鬥骑人工结果仍待，不旧 PASS 迁移、不发布未验 M5Stamp。

- [x] 用户批准一次定向测试peer初始化后已执行：4条相关记录删除，本机IRK及其余非校准有效记录保持；PHY校准blob更新单独归因，不冒称NVS全字节保持。私有维护镜像已撤回，生产e84a3dcf已回刷并verify_flash摘要通过。
- [x] 正常pair后e84a3dcf原完整配置E2E主流程通过：八组读取、拒绝错误事务、八组修改、普通复连、ROM重启持久化、HRS掩码触发服务表重建及重建后配置读取。
- [ ] 原配置恢复阶段GATT发现Unreachable，整项FAIL；随后保留配对ROM复位独立回读又报WinRT灾难性故障。原配置是否完成恢复尚未独立确认，不认定恢复成功，不继续控制耐久或发布，不再清pair放行。
- [ ] SC订阅持久化、发送/确认完整证据未闭合，不能因主流程局部通过认定全部重连异常解决。#13实物修复通过保留，#14仍进行中；#15/#16/#9依赖未解锁。
- [ ] 用户提出提速建议：推荐先沉淀统一本地环境入口与repo内harness，生产/诊断/一次性维护共享隔离增量构建；将可并行的离线回归与源码审查分开，但同一实物串口/BLE必须串行。方案尚未实施，不以降低门禁或跳过恢复提速。

## 前阶段：#13启动回调修复已实物验证，#14准备

- [x] 当前新生产安全/订阅缓存ASan/UBSan专项通过；新增真实IDF `ble_store_config_init` 覆盖→生产 `on_sync` 再安装→缓存/广播顺序及失败锁存阻断回归通过。不是完整无线或flash故障注入验收。
- [x] 补齐IDF_PYTHON_ENV_PATH后 `idf.py build` 通过，无原环境警告，生产app SHA仍为e84a3dcf3b398c5b4bd48d4ad26f7aa5c8b0df23d74dec94136de4569e006eb7、1153296字节。
- [x] 仅日志隔离镜像两次ROM启动实物确认：同步前read/write/delete=0、status=1，同步后read/write/delete/status=1、failed=0。该缺陷最小修复通过；不能据此宣称全部重连异常解决。
- [x] 诊断镜像已撤回，e84a3dcf无诊断生产候选刷入，esptool verify_flash摘要匹配；本轮未完成应用全字节read_flash，不冒称精确字节回读。WARN20秒启动无致命标志。
- [x] 原八组/DIS/15字节串号在复位后独立最终回读一致，连接已释放。ROM NVS两次独立24576字节读回相同，刷后NVS与刷前逐字节相同、10条配置/身份/绑定blob有效记录CRC核验通过；本轮未清任何配对/密钥、未写用户配置。
- [x] 完整Flash及stub分块读取遭USB短包，失败原件保留；单包窗口读取停滞已停止、ROM运行恢复。改用ROM小块NVS与分区表双读核验，不把局部备份冒称完整Flash备份。
- [ ] #14前置：Windows只读is_paired=false、板保留测试密钥。用户本轮明确允许仅定向清经核验的本轮电脑测试peer一次，保留本机IRK/其他客户端绑定/原配置，之后轮内不清绑定；维护源已准备，尚待刷写验证和正常配对。SC订阅落盘/发送/确认与跨表E2E仍待执行。
- [ ] main仍4ecf069，未提交本轮修复、未tag/Release；五轮控制耐久、完整新离线聚合及最终提交镜像门禁未完成。新鬥骑复测按当前要求恢复为待验，旧“跳过”仅作历史记录。

## 前一轮：启动回调覆盖已定位，最小修复已构建（历史续接）

- [x] 日志诊断确认：Windows每次未配对连接会订阅Service Changed（CCCD0200）；三次只读复连与服务表重建对照成功，不代表已绑定门禁通过。应用再次订阅被系统Access Denied拒绝，未绕过系统限制。
- [x] 实物启动日志两次确认项目存储读/写/删除包装回调已被覆盖（read=0/write=0/delete=0），容量状态回调仍在（status=1）。源码对应启动IRK路径中的标准存储重新初始化；不能据此断言已解决全部WinRT异常。
- [x] 用户批准最小修复与重新测试：新增 `security_store_activate`，同步完成、广播前重新核验NVS并安装包装回调；不重新初始化存储、不解除失败锁存，不改密钥策略、服务裁剪或共享IDF。测试已补回调被覆盖/重新安装/失败锁存场景，尚未执行新回归。
- [x] 最小修复e84a3dcf候选构建完成（1153296字节），尚未刷入；构建进程有IDF_PYTHON_ENV_PATH未设置警告，下一步补环境后复核并保留原日志。
- [x] 两次临时诊断镜像均已撤回，最近回刷caf973be通过esptool verify_flash；此前该镜像完整字节读回一致。随后独立 `callbackrestored` 核验原八组/DIS/15字节序列号保持，连接已释放。电脑仍未配对、板保留本轮测试密钥，不把此状态当已绑定验收。
- [ ] 当前main仍4ecf069，最小缓存和回调修复未提交；远端无v4.3.3 tag，未创建Release。续接任务按启动回调验证→已绑定跨表E2E→控制耐久与离线完整回归→提交及最终镜像P0→正式发行推进；新鬥骑复测仍按用户要求跳过。

## 2026-11-07 最小订阅缓存候选实物复验（仍阻断发行）

- [x] 用户已选择仅处理跨布局旧订阅，不固定服务表；新增 `ble_bond_cache` 对注册布局做SHA256摘要，布局变化时清除旧CCCD、保留已有Service Changed订阅并置变更标志，密钥和用户配置不清。相同布局及同Host重复同步不重复清理。
- [x] 隔离缓存候选构建0error，app1153152字节、SHA `caf973bedc351b51e1d61f3951b06b6e7ba971895af84f47b4472791b0bf2472`；应用区精确刷读一致，刷后独立原八组/DIS/15字节串号保持。初始化仅清经核验的唯一测试peer一次，非复连验收。
- [x] 真实Git副本缓存生产模块ASan/UBSan、原持久绑定安全和原BLE标准专项通过；缓存测试的标准store/NVS为替身，不等于完整无线或真实flash故障注入，完整新聚合尚未跑。
- [ ] 正常pair后原完整配置E2E失败：八组读取、事务错误拒绝、八组修改、普通复连与ROM重启持久化通过；掩码触发服务表重建后WinRT灾难性故障，自动恢复Unreachable。轮内未删除配对，不记通过；新候选五轮控制耐久未执行。
- [x] 保留绑定普通复位及定向Config发现仍失败；失败后NVS只读24576字节读取成功，布局摘要32字节且CRC有效、安全记录2条、CCCD记录0条。仅能说明采集时无Service Changed订阅，不能证明重建前订阅状态或全部异常唯一根因。完整Flash读取传输失败，部分原件保留，未当有效备份。
- [x] 仅为收尾清本轮电脑配对，板密钥和手机不清；定向提交原快照后回读、ROM重启回读，以及独立 `cacherecovered` 八组/DIS/串号均一致，连接释放。WARN启动20秒无致命标志，未宣称观察到全部任务INFO。
- [ ] 新缓存修复未提交，main仍4ecf069；未创建v4.3.3 tag/Release，合并旧bin不分发。需进一步核对Service Changed订阅/通知与客户端缓存刷新路径，不能靠清配对或旧候选PASS放行。标准Database Hash/Robust Caching会引入额外GATT和动态服务行为，尚未授权、未启用。

## 2026-11-07 最终提交镜像复跑（正式发行阻断）

- [x] 3745762配置E2E范围测试、a274bfe持久绑定生产修复、4ecf069发行文档分批提交并立即push；4ecf069对应CI完整通过，含锁定依赖全部浏览器入口和quick聚合。
- [x] 4ecf069干净worktree全新构建0error，通用C3/WARN/自动WiFiOFF/125bt定义与分区核验；app1151584字节、SHA5a6bb6bc…138c961应用区刷写精确回读，NVS未刷。
- [x] 最终ROM启动20秒无致命标志；原BLE自测五服务/DIS/Feature/范围/控制/ERG/Stop全部通过，各路17帧、320W实测321W，Stop后179W。
- [ ] 最终镜像复连与耐久FAIL：第一轮四路61帧/60.015秒后第二轮GATT Unreachable，自动恢复WinRT灾难性故障；未清配对冒充门禁通过。
- [x] 普通复位/定向发现仍失败，缓存发现Meta19字节被正确拒绝；仅为现场恢复清本轮电脑配对后，独立原八组/DIS/序列号一致、重启保持，连接释放。板上测试绑定未删除，系统单侧清记录后的重复pair限制仍在。
- [x] CCCD记录CRC有效但若干句柄已不匹配当前表，包含通知标志映射只读DIS；WinRT声明句柄与NimBLE值句柄已区分后重新归因。这是待修复线索，非所有WinRT错误唯一根因证明。
- [ ] v4.3.3无tag/Release/下载核验；合并bin只本地未通过发行门禁，不分发不发布。下节41209d候选PASS不替代最终5a6bb6bc镜像FAIL。

## 2026-11-07 v4.3.3 持久绑定续接（历史候选验证）

- [x] pair-only受控测试全程不写配置、不重建GATT；Windows首次加密成功，第二次建链后尝试恢复加密，HCI Encryption Change返回0x06/enabled0，随后Windows主动拆链。采集无事件丢失；StartEncryption及Pair参数被提供程序裁剪，不从短载荷推断密钥/EDIV/Rand。
- [x] 用户授权受控持久绑定修复与测试，覆盖此前无NVS绑定限制；仅清本次诊断新建Windows配对，手机与用户配置不改。最新4MiB Flash私有备份已保存校验。
- [x] 生产候选接标准NimBLE独立绑定namespace，容量4、ENC/ID分发、SC Just Works和FTMS WRITE_ENC保持；本机广播仍public，不启用本机RPA。满容量拒绝新增、不自动删除旧绑定；启动逐记录恢复校验、同身份更新落盘回读、写入失败保护已接线。
- [x] 新专项生产函数ASan/UBSan和实际IDF容量/重复配对前置分支通过；不代表完整无线或故障注入真机验收。
- [x] 第一持久绑定独立候选4.3.3/e3c0551 dirty构建完成，app1151328字节、125个bt编译单元不再带BONDING0，WARN/自动WiFi OFF、分区保持；首构建环境warning已补进程路径后消除，旧日志保留。
- [x] 第一持久绑定候选44145c…已刷，首次/独立复连/重启后三次HCI加密status0/enabled1、每次CPS8帧、原八组保持；服务表重建后的WinRT全量发现异常仍FAIL。第一次配置E2E测试上界错误1877修正至生产范围500–3000；原失败保存。
- [x] Service Changed新候选41209d…已刷，完整配置E2E（写入/错误路径/重启/GATT重建/恢复）通过，但运行时电脑无配对，不代表绑定跨表变化通过。恢复前的失败中只清测试电脑记录；经Flash确认仅本轮新增一个测试peer，用私有定向收尾镜像清该peer并保留本机IRK。回刷增量构建曾因复制时间戳复用收尾镜像，hash核查抓到，强制重编译后41209d…逐字节回读，主生产无清理逻辑，原日志保留。
- [x] 新源码离线full43/0、Host6237/0、mock48轮600.0秒通过；首full因子进程解释器缺serial/bleak及cJSON路径5FAIL保留，修正进程PATH/IDF_PATH后原断言通过。浏览器仍1.52环境，锁定1.64.1未完成。
- [x] 新Service Changed候选正常pair后五轮四路通知总计300.031秒、各路每轮60–61帧，全部控制响应正确、功率318–324W、空闲堆最小153116字节、发送/分配失败0；原八组恢复并重启回读，独立postsoak再次一致，不在轮间清绑定。首漏pair失败ATT0x05原件保留，未降认证。
- [x] 已绑定状态完整八组E2E（错误路径/修改/复连/重启/GATT重建/服务重新发现/原配置恢复）全部通过，未清配对；独立postbondede2e回读一致。WARN候选ROM启动标志完整、20秒未发现panic/WDT/Backtrace。
- [x] 用户收到当前持久绑定候选自动验证结果后明确回复“继续发布，继续发版”。鬥骑复测仍跳过，不记新手机PASS。
- [ ] 最终已提交镜像构建与完整P0、tag/Release/下载/Pages仍待执行。
- 鬥骑本新候选按用户要求跳过复测；旧手机通过仅作历史。后续未完成项按本节新事实更新，不用下面旧构建/无绑定回归替代。

## 2026-11-07 v4.3.3 本轮正式发版门禁（历史准备轮）

- [x] 用户指定通用C3、v4.3.3正式版；跳过鬥骑新版本复测，不沿用旧镜像PASS。
- [x] 现场Windows目标仍为已配对；用户授权仅清该旧配对，完整八组/DIS/默认序列号快照立即恢复读取，未写配置，手机未改。
- [x] 本轮4MiB完整Flash私有备份读取成功、大小与SHA256已核验。
- [x] 4.3.3/e3c0551 dirty独立候选构建完成、125个bt单元安全定义核验，正式WARN日志/禁止自动WiFi保持；295/0一致性通过，首次三处文档漂移失败保留。
- [x] 留板4.3.2/669127d受控复核：普通双次新连接通过；首次SC控制Request/Start/320W/Stop通过（323W），断开前原配置恢复提交已确认；第二次新连接GATT Unreachable失败。清理测试新建Windows配对后原八组/DIS/串号独立回读一致、连接释放。
- [x] 离线full最终43项通过/0失败，Host6237/0；10分钟mock48轮600.2秒、序列号/真实NimBLE安全分支通过。9组浏览器原断言使用playwright1.52.0与预装Chromium通过；锁定1.64.1缺Chromium的安装等待被中止，锁文件未改，该依赖版本浏览器运行未完成。
- [ ] 正式发布暂停：候选4.3.3尚未刷写、未形成本轮完整P0。加密后重复连接缺陷不能靠每轮unpair放行；当前commit/tag/Release/Pages均未执行。
- 无实物m5stamp不参与本轮正式发行；人工按钮/LED/热点/跑步App等不得沿用历史通过。

## 2026-11-07 鬥骑会话加密修复与用户验收

- [x] 修复前手机20轮证据为FTMS认证触发SMP失败后手机主动拆链；不是采集窗内App进程反复崩溃，序列号15字节已正常。
- [x] 最小会话加密修复：本项目bt编译期无绑定、host启动前ENOENT读取回调；保留SC Just Works/FTMS加密、不持久化bond，不改通知或用户配置。
- [x] 通用C3候选4.3.2/669127d dirty已刷，app d501cc24…逐字节回读匹配；原八组/DIS/序列号保持。Flash差异仅phy/cal_data有效记录更新，用户记录CRC保持，原始失败保留。
- [x] 构建0error、Host6237/0与生产专项/静态、mock15轮180.5秒通过；Windows首次正常配对后控制/ERG/Stop通过，320W最后324W、四路各12帧、空闲堆155460字节。
- [x] 用户本轮确认鬥骑正常连接；手机SC加密成功、1次连接/0次断开、24次控制Status0，Request/Start正确，FTMS去重340通知/356.973秒、无SMP失败/当前退出。0x11正常Not Supported未拆链，不等于新增控制支持或页面全部数值验收。
- [x] 新安全回归接质量、quick/full、双板构建前门禁；完整[验收与边界](docs/dev/46-qidou-session-security-fix.md)已记录。
- [ ] 独立保留：Windows后续GATT Unreachable（配置E2E首次读取前失败，无写入）、双次重连未跑；跑步加密/m5stamp实物/实体按钮/长时跨App/完整发行门禁未闭合。本轮只提交修复，不升版本、不创建新发行、不干扰手机连接。

## 2026-11-07 v4.3.2 预发布与 BINAVI 连接结项

- [x] 版本号 4.3.2 落地（`bikepower_config.h` 三处版本常量 → `4.3.2`，`FIRMWARE_STABLE_VERSION` 保持 `4.0.0`），文档事实与四处一致性文档同步；一致性 295 通过 0 失败、docs 门禁 79 通过 2 警告 0 失败。
- [x] 7 个主题提交推送到 `main`，HEAD `5fed5c3`；tag `v4.3.2`（annotated）指向同一提交。
- [x] CI 首跑抓出门户内嵌生产 JS 漂移（`tools/web/phone-portal-source.js` 未随 `main/web/app.js` 同步，断言"屏幕必须使用当前生产 JS"失败），按生成器重跑后转绿；push 与 release 触发的 Pages 部署均 success。
- [x] 双板正式产物：merged 各 1204368 字节、app 各 1138832 字节；generic-c3 `fe2f9d20…`、m5stamp-c3 `6205fd93…`、总包 `272b81fc…`；release 门禁 10 附件/双板/zip 16 条目通过，上传后下载回读哈希一致。
- [x] GitHub 预发布已建（`isPrerelease: true`，不占 latest）：<https://github.com/MengEn-Ink/bikepower-c/releases/tag/v4.3.2>。
- [x] 真机 P0：`serial_boot`/`ble_config_rw`/`ble_reconnect`/`soak_5min` PASS，`ble_cycling` FAIL（FTMS 未配对 ATT 0x05，ERG 未验，未放宽认证）。
- [x] **BINAVI 码表实测通过**：可连接，功率与踏频稳定连续。板端 45 秒采样 CPS/CSC/HRS 各 34 帧，功率 278 W、曲柄累计 1064、心率 161 bpm；默认 mask `07` 已满足"功率里带踏频"，兼容位 bit3 无需启用。
- [x] 心率一项码表侧未显示，板端 HRS 正常；用户确认不再追究，按码表不取该路结项，不列为固件缺陷。结项说明见 [docs/dev/45-binavi-connection-closeout.md](docs/dev/45-binavi-connection-closeout.md)。
- [ ] 仍开放：m5stamp-c3 实物 P0（无实物）、FTMS 配对后 ERG、兼容位 mask15 窗口内 300 秒与复连 60 秒、按钮/LED/手机 Captive Portal/Zwift 等人工项。

---

## 2026-11-07 端到端复跑与发版准备（本地候选，仍未通过码表数值验收）

- [x] 浏览器回归首次可执行即抓出真实缺陷：`tools/web/ble-monitor.html` 的“踏频随功率”复选框把判断表达式当字符串传给 `configCheck`，非空字符串恒真，mask7 设备上页面初始即勾选 bit3（立刻置脏，保存会静默把 bit3 写进设备）。改为布尔表达式 `!!(c.broadcast_mask&8)` 后 light/dark 全部通过。
- [x] 含修复双板候选重建各 1138832 字节：generic-c3 `c97142a6…6e4d4e` 已烧入并 `verify OK (digest matched)`；m5stamp-c3 `8742473f…7b2a18` 仅构建。
- [x] 新固件上八组配置 E2E（含错误路径/重启 NVS/GATT 重建/掩码触发重广播/原配置恢复）与两次独立扫描连接状态机 PASS；烧录后与 E2E 后两次只读回读均 `equal_original True`、mask `07`、meta `010eff0f0100000030000000`、errors `[]`、released `True`。
- [x] 主机单测 Linux 6237 通过 0 失败；Windows 缺 C 编译器的协议矢量/设备遥测两项在 Linux 复跑通过；门户 runtime/faults 补齐 ESP-IDF cJSON 后通过；三项浏览器回归在 playwright@1.52.0 + 预装 chromium-1169 下通过；docs 门禁 79 通过 2 警告 0 失败。
- [ ] 仍阻断：BINAVI 三路读数无输出、兼容位窗口内 mask15 长时与复连验收、双板正式产物与每板 P0、最终提交与发布授权。清单见 tests/reports/binavi-release-prep-20261107/release-todo.md。
- 只本地，不提交/推送/发布，正式版本 4.3.1 不动。

---

## 2026-11-07 BINAVI兼容位核对（本地候选，未通过码表数值验收）

- [x] 新增默认关闭“踏频随功率”bit3，骑行功率+踏频时取消独立CSC，保留CPS曲柄字段/HRS，原默认mask7与八组长度/schema14不变。Host6237/0、7项工具专项、双板新app1138416字节构建通过；generic已烧入，m5stamp未实物验收。
- [x] 电脑mask15实测无CSC、CPS/HRS/FTMS/DIS仍在，12包CPS可换算89–90rpm，广播CPS/FTMS+HRS且无CSC。默认关闭，不等于BINAVI验收通过。
- [x] 用户本轮反馈无本板功率/踏频/心率，HR40正常。日志确认兼容位14:39恢复，而人工会话约14:42才开始，本轮不能评价mask15；恢复后目标已保存pwr建链/MTU64/服务发现约43秒后码表主动关闭并切另一功率设备，未见旧15秒data_timeout。
- [x] 只读复验mask7三路CPS17/CSC17/HRS18通知、退订安静/连接释放；应用区verify为新compat候选1138416字节，ROMrun后八组与原快照逐字节相同。当前留板是新WARN compat候选、兼容位关闭，未退回旧WARN应用。
- [x] 加固临时A/B工具截止时间、恢复后ready失效、取消/恢复失败非零退出；4项离线故障回归通过，历史失败原件保留。未重新启动实物写入。
- [ ] 有效窗口内mask15功率+踏频数值和300秒/复连60秒验收；已保存pwr建链但用户无读数需同期CCCD/通知/页面证据；本板HRS独立发现、多角色/客户端新位保留、cad列表/DIS/CPCP与全产品门禁仍阻断发布。
- [x] 设备门户加固：取消功率/踏频即清兼容位，“至少一项广播”只算真实数据位，保存前拒绝孤立兼容位；双板重建1138832字节，generic烧入verify OK，烧录后八组回读与原快照一致、mask7、连接已释放。
- [x] 手机离线手册按新门户重新生成且`--check`一致，修正Windows CRLF误判；`docs`门禁79通过/2警告/0失败。
- [ ] Playwright浏览器回归仍缺浏览器资源未执行；test_audit_regressions在Windows缺`cc`无法运行（环境限制，非回归）。
- 只本地，不提交/推送/发布，正式版本4.3.1不动；新日志和边界见 [最新核对](docs/dev/44-binavi-connection-fix.md)。以下为先前阶段历史。

## 2026-11-07 BINAVI上线前准备（连接修复版，本地已交付）

- [x] 接入连接恢复/标准回归至质量、quick/full（CI入口）与双板构建门禁；配置测试禁缓存/精确目标/ROMrun/Meta fence和取消异常恢复，重连保持断开不再假PASS，release图像路径跨平台修正。
- [x] 本轮Linux定向21步通过、Host6233/0、mock15轮180.4秒；Windows传输8项/协议/门禁/发布样例通过。双板WARN独立构建0错误，业务C源与当前留板候选相同；未烧录新构建镜像。
- [x] 配置E2E最终全量复跑通过及原八组NVS恢复；第二轮WinRT取消的恢复缺口已修，独立基线恢复核验成功；失败日志保留。正式重连入口两次8秒保持与断开通过。
- [x] 本机五分钟三路各300通知，独立重连60秒各60通知，submitted合计1080/各失败0、堆155084字节，退订/配置保持与释放通过；实物app只读verify匹配，最终八组/DIS原样恢复。
- [ ] **BINAVI功率最终验收未通过**：用户仍只有踏频，新日志目标cbsc→cad46秒无旧15秒超时，未发起本板pwr连接；已有pwr成功是另一设备。分类/角色问题不在连接修复版中盲改，不能宣布正式上线。完整产品P0/双板实物、FTMS配对、按钮/LED/无线共存仍待验收。
- [x] 源码摘要过期版本4.3.0已按源码生成4.3.1，最终文档聚合79PASS/2工作区WARN/0FAIL。
- [ ] 实际quick聚合4FAIL（隔离源缺.git、3项浏览器依赖缺失），连接专项/标准/工具8项通过；全量strict/full仍未执行，不标总门禁PASS，发布阻断已入报告。
- 版本4.3.1不变，不提交/推送/发布；发现/多角色/cad保存/详情/CPCP独立待办，详见 [最新准备](docs/dev/44-binavi-connection-fix.md#最新上线前准备连接修复版已交付但未通过正式上线门禁)。

## 2026-11-07 BINAVI连接状态修复（历史本地候选）

- 收尾决定：当前实物排查停止，保留已验证连接状态修复与测试；原WARN候选/八组mask7及身份已恢复核验。首次发现、多角色、cad列表、详情显示及校准分为独立待项，未证实项不继续盲改；未提交发布，详见44报告顶部收尾决策。

- [x] 只日志实测确认：BINAVI已开启CSC通知，但CONNECT status26使应用保持未连接，订阅被丢弃、15秒超时；原Flash已恢复，证据见 `tests/reports/binavi-usb-diagnosis-20261107/diagnosis.md`。
- [x] 用户授权继续修复和测试；Host确认真实外设连接才接纳status26，早到订阅补确认，同句柄重复确认不清空订阅；保留逐特征通知、真实失败/异句柄隔离与断开清理。
- [x] 当前候选ESP-IDF、原函数RED/GREEN、标准契约、6233/0与三分钟mock门禁通过，应用区刷写verify一致；电脑CPS/CSC三阶段16–17通知、完整八组配置重启/GATT重建/恢复、两次独立重连通过。首次缓存/复位读取失败已保留并复跑原断言通过。
- [x] 续查BINAVI已能记录踏频：新日志cbsc→cad，首段101秒无15秒超时；第二段重连仅17秒后正常关机。临时掩码7→1功率相关服务对照成功pwr/BLE并保存107秒；原八组恢复、重启回读一致，连接释放。
- [x] 临时详情页诊断并完整恢复：当前候选4MB新备份/实物verify、隔离读日志构建/门禁及电脑校准通过；已保存pwr条目在原mask7重连122秒，码表读取厂商/序列号/固件/软件非空rc0，未观察到名称/型号读取回调；用户仍见四项空白。已完整恢复WARN候选，八组与身份一致、连接释放，无提交发布。
- [x] 用户详情页原图确认目标传感器ID正常，制造商/软件版本/型号/序列号均`--`，该页没有名称字段；制造商/软件版本/序列号读取服务端rc0但未显示，型号未观察到请求。未盲补字段，待同版本码表正常BLE功率计对照。
- [x] 用户指定HR40精确只读对照完成、连接释放：制造商iGPSPORT/软件V1.01非空，型号/序列号特征缺失；新码表HRM/BLE日志也有V1.01，截图软件仍`--`。对照并非四项齐全功率计，约11秒后reason0x08断开，非稳定参考；仅Read，无新增设备配置/烧录。
- [x] HR40连接中补测：用户确认读数正常，目标hrm/BLE84秒至正常关机，详情页约79秒无断开；新版截图制造商正常、软件仍`--`。排除仅离线解释，未重写固件或身份；型号/序列号在HR40本身缺失，仍不是CPS完整对照。
- [ ] 第二次60秒、混合服务三路接入、心率独立目标验收、列表/详情显示和CPS校准仍待证据。电脑三路同连CPS17/CSC17/HRS16通知，DIS四项非空；不盲补身份/校准。当前候选留板mask7，未提交发布，详见 [修复验证](docs/dev/44-binavi-connection-fix.md)。

## 2026-11-07 鬥骑序列号修复与刷写

- [x] USB复现确认已建链/服务发现成功，序列号成功零长度后应用不再推进；独立电脑可接收功率，根因仍待目标App对照复测。
- [x] 默认序列号改为出厂eFuse派生稳定非空值，保留非空覆盖优先、不新增NVS键；生产函数ASan/UBSan、Host6233/0、骑行服务与标准契约、静态/门户及3分钟mock通过。
- [x] generic-c3当前源码独立构建并刷写；4MB完整Flash已备份，三个镜像段回读一致；串口两次启动无致命异常，序列号15字节且重启不变、八组配置和身份覆盖一致、CPS/CSC各10条通知，电脑连接已释放。
- [x] 鬥骑功率计入口人工复测：用户反馈“可以了”，授权提交与发布；长时数据稳定未单独报告。当前真实桥接配置保留，最新源码按已提交设计不提供FTMS，不为适配测试开启模拟/心率；首次脚本FTMS假设失败与NVS字节变化边界见 [修复验证](docs/dev/43-qidou-serial-fix.md)。
- 本轮未提交、推送、tag或发布；仍为4.3.0候选，app SHA256绑定本次dirty源码，旧正式版本PASS不代替本轮App验收。

## Pages 配网引导与授权提交部署

- [x] 主设备配网演示写明开启设备WiFi热点，并提供手机连接/配置/保存退出的三步引导与手机演示入口；不恢复已删除的重复二级教程。
- [x] 用户已授权将全站版式、两侧适配采集、移动介绍/场景及本次引导提交main并部署；此前“不提交/不部署”为本地实施阶段记录。当前部署证据查对应提交的GitHub Actions，不以旧成功任务代替。
- 本轮不改固件或设备热点生产代码，不进行USB/真机/Safari验收。手机生成来源与独立HTML同步、截图滚动至iframe后，原严格专项0像素差异/坐标触屏通过；历史失败记录保留，完整入口及CI结果独立判断。

- [x] 本次最终完整浏览器入口通过，原手机精确/像素/坐标触屏用例未放宽或跳过；当前CI和Pages仍按新提交结果核验。

## Pages 移动首页继续精简（本地预览）

- [x] 截图中的六个重复二级教程区已从移动 DOM 删除；新增 ESP32-C3 开源项目介绍、四个使用场景与电脑入口，主设备/手机演示保持。
- [x] 双主题六宽度教学、四宽度操作演示与离线无网络、新采集与桌面七路由回归通过；离线版和预览同步。范围及边界见 [移动精简记录](docs/dev/42-cycling-compatibility-capture.md#移动首页继续精简)。
- [ ] 旧手机缩放 iframe 触屏坐标保存失败仍未解决；本轮未执行真机/Safari验证，不提交、部署、烧录。

## Pages 骑行端适配采集重设计（本地预览）

- [x] 两侧独立采集第三方设备与开发板，默认逐台10秒通知采样，分别标识保存、刷新恢复、单侧导入导出；可尝试双连，失败保留原信息。
- [x] 结果优先展示服务、特征、属性、能力位、读取值、通知格式/频率差异与补齐方向；未知采集不判缺失，旧身份模板折叠。
- [x] 移动端FAQ文字列表移除，保留排查演示。23项模型、新采集双主题、既有兼容/交接/注入防护、教学/布局/解析与站点回归通过，详见 [采集记录](docs/dev/42-cycling-compatibility-capture.md)。
- [ ] 两台真实设备采集/双连、目标骑行端实测未执行；本轮不改固件或热点页面，不提交、部署、烧录。前轮手机触屏失败未修复。

## 2026-11-06 Pages 全站布局更新（本地预览）

- [x] 参考 MoteDeck 的轻导航与演示讲解层级，整个 Pages 统一排版；使用指南 / 设备工具 / 诊断三个分区保留全部七个原路由。
- [x] 首页演示前置、任务与目录后置；基础信息按需展开。工具页统一标题、宽度、间距，保留双主题、金色强调和真实会话逻辑。
- [x] 单元 46 项、页面静态契约与站点打包 14 项通过；新版式浅深主题三桌面宽度通过，完整浏览器最终复验结果见 [布局更新记录](docs/dev/41-pages-layout-refresh.md)。
- [ ] 完整浏览器回归仍未通过：缩放手机iframe触屏坐标保存未命中控件，详细证据与边界见布局更新记录。真机/Safari未执行。本轮不改设备热点配网页或固件，不提交、推送、部署或烧录。

## 2026-11-06 Pages 操作演示（本地完成）

- [x] 按批准方案拆分设备/手机入口；完整手机机身复用真实配置页，保存失败、重试与关闭按真实页面结果推进；功率计、跑步和补充配置教程共用屏幕。
- [x] 单 iframe 生命周期、内存接口与 sandbox/CSP 隔离；站点、离线手册和独立 HTML 自动同步页面来源。详见 [方案与实施](docs/dev/40-phone-operation-demo-plan.md)。
- [x] 真实手机 MP4/GIF 与双主题效果图、设备+手机合并视频已生成；控件布局、实际保存/扫描/0W/跑步/名称与最终 HTTP 站点通过，文档门禁 79 PASS / 2 工作区 WARN / 0 FAIL。
- [x] 按反馈扩大灯光与背景，主演示提前，补齐 15 类步骤动画；短句说明和必要注意事项替代长段用户文案，手机离线版与动画产物同步。
- [x] 修订回归：Node 46 项、双主题四宽度、热点逐步/折叠暂停/光晕范围/离线通过，既有教学和站点打包通过。
- [x] 找到合宙 CORE-ESP32C3 官方板图，按实际位置制作蓝色 PCB 动画示意。
- [x] 首页任务入口，桌面/手机四类教学：BOOT 配网、草稿保存、0W 校正保护、网页/App 连接交接；支持键盘持按、二次确认、超时取消及减少动画。
- [x] Node 45 项与 Pages 完整浏览器回归通过；新演示浅深主题四宽度、file 离线、无设备请求；站点 14 项与新组件视觉扫描通过。
- [x] 独立 HTML、7 秒配网动画与 25 秒操作视频、效果图已交付；手机手册同步。详见 [实施记录](docs/dev/39-pages-operation-demos.md)。
- [x] 用户已授权提交与部署；功能、测试和 Linux 临时目录兼容修复分批推送，文档与演示产物随本提交同步。Pages 发布状态以 GitHub Actions 最新工作流为准。
- [ ] 官方 D4/D5 有效电平与 generic 默认不同，物理按钮/灯效、热点/App 操作仍需实物核对。

## 2026-11-06 BLE / Pages 审查修复与提交（未发布）

- [x] 历史11项问题已实质修复并补生产/Chromium回归；RSC距离控制点、FTMS加密属性、逐特征CCCD、控制mailbox实际应用后确认已接线。
- [x] Pages八组完整读取/导出/保存保留备机，不新增绑定编辑；Meta前后变化拒绝混合快照，重读失败保留旧完整数据。真实桥接不声明FTMS，模拟骑行仍保留。
- [x] 保留+200%增加语义100W→300W/wire3000；0W、2000W、−50%与±200W保护不变，无schema/存储wire变更。
- [x] 完整提交前门禁120PASS/2工作区WARN/0FAIL（含ESP-IDF构建），Host6233/0、NVS3589、双主题浏览器及mock15轮182.0秒；最终退订清理已完整复跑门禁与生产专项通过。
- [x] 源码三批 `b33eeb2`（BLE核心）、`ee65b6a`（Pages）、`2f2611a`（门禁）已正常commit并逐批立即push；保留提交钩子与已推送历史，文档批同步本记录。
- [ ] 当前候选的实物Encryption/CCCD/ServiceChanged/App、物理flash与无线耐久验收；本轮不烧录、不tag/Release、不默认在线文档。
- 下方只在本地/不提交描述保留当时历史；最新提交状态以本节与会话交付记录为准。

## 2026-11-06 桥接百分比上限调整（未提交/未发布）

- [x] 用户确认相对偏移最高 +200%，100W → 300W；底层总倍率上限 3000，保留原默认及旧值语义。
- [x] 固件、门户数值/滑杆、Pages 百分比显示及采集、mock 范围一致；−50% 下限、±200W 与输出上限 2000W/0W 保护不变。
- [x] 边界计算、BLE/JSON 往返及 NVS 保存重载通过，手机/桌面门户保存刷新 +200% 通过；最终门禁见会话交付记录。
- 旧固件仍最多 +50%；必须含本改动的固件才能保存 +200%。本轮仅修改本地，不烧录、不提交推送、不发布或部署。

## 2026-11-06 审查修复提交前复验（未发布）

- [x] 用户授权测试通过后提交；重新 fetch 确认远端基线仍为 `a37f372`，未丢弃本地修改。
- [x] 本次严格门禁 117 PASS / 2 工作区 WARN / 0 FAIL，无依赖跳过，exit 0；独立 ESP-IDF 编译 app `0x115320`、factory 余量 72%。
- [x] NVS ASan/UBSan 3584 断言、普通 Host 与严格 ASan/UBSan 6233/0；核心 mock 15 轮、180.9 秒，正常退出与报告落盘。
- [x] `05a8627` 配置修复、`2c4b0fc` 双槽持久化、`ebc26a7` 严格门禁已分批推送 main；文档批记录本次结果。
- 未烧录、未打 tag、未发布固件；实物断电、满分区、无线共存及 App 联调仍为 `NOT_RUN`。下方两轮“只在本地”描述是当时阶段历史，不是当前提交状态。

## 2026-11-06 持久化稳定性加固（未发布）

- [x] 生产 immediate-write 替身复现多键 NVS 失败后混合配置；完成 config+DIS 显式双槽、CRC、代次和提交标记回读。
- [x] 门户配置/身份联合提交，单独身份写入保存当前引擎；去掉事后身份回滚，旧键只读迁移保留。
- [x] 失败/截断/回读损坏/模拟掉电、首次迁移/腐败回退/代次回绕、最大长度和 1000 次保存重载回归；提交不确定闭锁保存。
- [x] host Makefile 头文件依赖补齐；质量门禁增加 `--strict`、host returncode 校验与专项 180 秒超时。
- [x] 最终 NVS sanitizer 3584 断言、既有 host 6233/0、严格全量门禁 117 PASS / 2 工作区 WARN / 0 FAIL；最终编译 app `0x115320`、factory 余量 72%。
- [x] 本轮三分钟 mock 耐久 15 轮、181.1 秒、exit 0，正常退出并落盘报告；不是实际 flash 验收。
- 当前构建/门禁与真实硬件边界见 [稳定性加固](docs/dev/38-persistence-stability-hardening.md)。未烧录、未提交推送、未发布；旧固件降级不读取迁移后新保存配置。

## 2026-11-06 项目审查与局部优化（未发布）

- [x] main 从 `ab9062a` 仅快进到 `a37f372`，更新前无本地改动；审查核心协议、配置、跑步、桥接、NVS、RF 与遥测。
- [x] 新增失败用例复现完整配置覆盖跑步用户步频、非法名称解析成功回报与 Unicode 损坏；局部修复后 host/严格 ASan/UBSan 6233/0。
- [x] 修复 mock 继承 SIGTERM 忽略及屏蔽状态的退出挂起，专门回归通过并接入总质量门禁；历史首轮 15 个循环业务通过但收尾失败不算完整耐久 PASS。
- [x] 独立 ESP-IDF 编译与最后源码复编通过；app `0x1157d0`，factory 剩余 72%。Node 会话/教学 36/0、工具台与状态页双主题浏览器通过。
- [x] 最终全量离线质量门禁 116 PASS / 2 工作区 WARN / 0 FAIL；五项依赖缺失已补齐，无依赖跳过。
- [x] 三分钟耐久最终复跑 15 轮、180.1 秒、exit 0，报告正常生成。
- [x] 当时发现的多键 NVS 跨键原子性缺陷已由后续双槽提交修复；实物断电与满分区验证仍待。
- 本轮全部修改只在本地，未提交推送、未烧录、未打 tag/发布。最终门禁与耐久结果、问题优先级见 [审查报告](docs/dev/37-project-review-and-optimization.md)。

## 2026-11-06 v4.3.0 正式发布验证

- [x] 版本统一 4.3.0（`main/bikepower_config.h` 固件/修复版、AGENTS、PROGRESS、CHANGELOG、docs、Pages 工具与 mock），`check_config_consistency.py` 282 通过 / 0 失败。
- [x] 从全新 `sdkconfig.defaults` 生成 generic-c3 配置构建，`verify_build.py` 全部 PASS：版本 4.3.0、target esp32c3、`MAX_CCCDS=16`、运行统计与 esp_timer 开启、4MB、未误选 M5Stamp、HEAD=ab9062a；app `0x1155f0`，app SHA256 `2ce668bc…fc132`。
- [x] 合并单文件 `build/release/generic-c3-v4.3.0.bin`（1201808 字节）已烧录并按 bootloader/partition/app 三段回读比对，全部一致；整段 `verify_flash` 因合并镜像含 NVS 空洞不适用，改用分段比对。
- [x] host 单测 6115 通过 / 0 失败（含遥测四组人工真值、桥接主备、生产会话 ASan/UBSan）；BLE 标准契约与协议向量通过；门户三档宽度（320/390/1440）渲染与保存/桥接/运行断言通过。Windows 侧 14 项静态与 mock 门禁全部 exit=0。
- [x] 真机（COM204 / 10:20:BA:CC:34:52 / generic-c3）：串口启动 ROM 标志与无致命异常；骑行五服务 + FTMS ERG 收敛 + Stop/Pause 通过；双次扫描/连接/断开通过；5 分钟耐久 10 轮 324.4 秒、204 条 CPS、扫描/连接失败 0；新增遥测四组通知、CPU、RSSI、堆、退订与双次重连通过（45 秒探针 boot id 未变）；八组配置读写、错误路径、NVS 重启持久化、GATT 重建与恢复通过。
- `NOT_RUN`：跑步 RSC/FTMS 真机、门户手机端、按钮短/长按、LED 灯效、WiFi 二次确认、Zwift 与跑步 App 联调未在本轮执行（按钮/LED/手机项需人工）。
- 已知环境行为：开发板被 Windows 以已配对身份自动重连时会占满唯一外设链路并停止广播，其他主机扫描/连接失败；测试通过复位后立即抢占连接规避。DIS 身份覆盖（NVS `bp_ident`，当前为 `PM_2.97_251011`）会让 DIS 固件版本偏离编译值，验收时临时清空并在测试后原样写回。
- 证据：`tests/reports/device-acceptance-generic-c3.json`（firmware=4.3.0 / git=ab9062a，P0 5/5 PASS，strict 校验通过）；日志见 `tests/reports/release-ab9062a-20261106/`。

## 2026-11-05 设备状态与 CPU 遥测

- [x] 独立四组只读 GATT 快照、20 字节编码、CPU 窗口、堆、host RSSI 和生命周期清理。
- [x] Pages 状态路由、常驻百分比、趋势与独立窗口；页面/窗口分别暂停，旧固件降级，手机状态直链。
- [x] 常驻数值收进右上角主题按钮左侧，显示小字余量与占比；390/1280px 浅深主题的位置、点击详情及既有网页矩阵验证通过。
- [x] 手机单文件原型同步右上角数值布局；断网下 320/390px 双主题和详情交互通过，Pages 打包提供 `device-status-mobile.html` 在线入口，数据为演示示例。
- [x] 人工协议真值、生产 GATT sanitizer、客户端回滚/并发取消、双主题手机/桌面交互及既有网页矩阵通过。
- 双板构建、最终门禁与推送部署结果见 [遥测验证](docs/dev/36-device-telemetry-verification.md)。
- [x] `6eacfb5` 固件、`50ca3c8` Pages、`6b34641` 文档已分批推送；源码 CI `42039755165` 和 Pages `42040464349` 成功。公网三项遥测资源与本地一致，390/1280px 两主题实际浏览器交互通过。
- `NOT_RUN`：无 ESP32 USB 串口，本轮烧录、CPU 真实开销、堆余量、RSSI 与 WiFi/BLE 共存耐久仍待实物验证；未发布固件/未创建 tag。

## 2026-11-05 BLE 提交合并

- [x] 用户授权“先提交合并”，确认 main 与远端基线一致。
- [x] `7b9fccf`：固件标准能力、跨特征响应队列与生产协议回归，已推送 main。
- [x] `8e387fe`：Pages 兼容诊断、连接交接与自动化回归，已推送 main。
- 文档批同步规范、手册及验证报告；最终 CI 与 Pages 状态按最终提交核对。独立设备状态原型未纳入提交，固件仍未发布、未打 tag。

## 2026-11-05 BLE 能力与稳定性复核

- [x] 复现并修复跨特征 indication 竞争、跑步部分掩码无 RSC、来源切换 Feature 变化与桥接心率声明遗漏。
- [x] FTMS/配置操作先预留响应位置；容量不足拒绝执行，异步 COMMIT 与连接代次隔离。
- [x] 修复 Pages 控制/范围/Treadmill 诊断及连接交接，21 项与双主题浏览器回归通过。
- [x] 生产函数 sanitizer、Host 6115/0、协议向量、桥接与跑步控制回归通过。
- `NOT_RUN`：串口仅三个 macOS 系统端口，新候选烧录、真机时序与骑鬥/码表验收尚不可执行；源码已推送 main，固件未发布。最终双板构建及门禁见 [复核报告](docs/dev/34-ble-compatibility-recheck.md)。

## 2026-11-05 BLE 标准一致性补测

- [x] 修正 CPS/跑步 FTMS 位图、功率/速度范围、Notify/Write+Indicate 属性、部分广播与 FTMS Service Data。
- [x] 生产回调验证订阅/控制权/串行、全部现有控制操作、非法长度/边界、状态通知、GAP 断开/复位及 indication 失败。
- [x] Pages 增加目标范围诊断，修正 FTMS 机器能力位解析；真机脚本同步范围、属性与 Stop/Pause 参数。
- [x] Host 6115/0、总质量门禁 114 PASS / 2 dirty WARN / 0 FAIL、quick 操作门禁、180 秒 15 轮核心耐久及双板编译通过。
- `NOT_RUN`：新固件烧录、原始广播、双 profile 真机控制、骑鬥/码表连续 5 次连接与 30 分钟数据稳定；未检测到 ESP32 串口。FTMS Encryption 配对策略尚未实现，不宣称完整认证合规。
- [补测范围与证据](docs/dev/33-ble-standard-test-plan.md)。源码提交状态见上方记录，固件未发布。

## 2026-11-05 BLE 标准特征与兼容诊断

- [x] 补齐 CPS Feature / Sensor Location、CSC Feature 与 Measurement Notify 属性；生产 GATT 及回调 ASan/UBSan、协议向量通过，真机检查脚本同步。
- [x] Pages 支持自由填写 BLE 软件/码表、角色与失败阶段，固定双快照、通知证据、三类诊断、私有 UUID 授权及 JSON 往返。
- [x] 实测交接释放全部同源标签和在途 GATT，刷新保持暂停；人工结果绑定快照/场景，导入不变成自动证据。
- [x] 14 项模型规则、生产页面读失败/注入防护/双主题/跨标签回归、原 Pages 36 项会话及六种宽度回归通过。
- [x] Host 6115/0、协议向量及双板正式配置独立编译通过；app 均 `0x113b60`，factory 剩余 72%。
- [x] 完整质量门禁 `--no-build`：113 PASS / 2 未提交工作区 WARN / 0 FAIL；58 份文档链接与源码事实、离线手册一致性通过。
- `NOT_RUN`：新特征实际发现与读取、第三方软件/码表连续连接及 30 分钟数据验收；无 ESP32 USB 串口和对应目标设备。源码已推送 main，固件未发布。
- 详见 [实现与验证](docs/dev/32-ble-compatibility-diagnosis.md)；本地预览 `http://127.0.0.1:8768/#/compare`。

## 2026-11-05 仓库进一步精简

- [x] 清理六个祖先关系明确的已合并本地与远端分支；移除旧工作树并保留历史报告。
- [x] 删除未参与生产功能的 C 模板库实现和未调用板型接口，保留扫描与 DIS 身份数据结构。
- [x] 精简后 Host 6115/0、桥接生产会话/扫描/主备 sanitizer 及板型门禁通过。
- [x] README 收敛为入口，12 份阶段设计/报告归档，删除 25 张旧图或重复图，五组技术图修正并统一 SVG 来源。
- [x] 核对 Pages 桌面/手机手册、当前保存与关闭流程、跑步控制范围和三设备桥接；离线手册改为从 Pages 生成并门禁检查。
- [x] 源码 `8f92bbd`、构建配置 `b5fc2df`、文档/配图/生成工具 `2232bb4` 已按主题独立提交并推送。
- [x] 文档批 CI `42008536731` 与 Pages `42009273217` 均成功；线上源码、HTML 和两张分发配图与 `2232bb4` 一致，1280/390px 两主题及视觉复核通过。
- 文档、配图和 Pages 本轮结果见 [仓库治理报告](docs/dev/31-repository-hygiene-report.md)。

## 2026-11-05 源码清理与文档治理

- [x] 清除单设备重试常量、无生产调用接口和只写字段，补主任务/邮箱/快照契约与测试产物忽略规则。
- [x] ASan 精确短 JSON 复现并修复旧配置空地址越界；八组 E2E 夹具补主设备并防身份重复，已有备选保留地址。
- [x] 用户手册按钮方向、500ms 阈值及 3s 确认窗口对齐源码；同步八组/三设备 Code Wiki、测试入口和规则，归档两份已执行计划。
- [x] full operation gate 36 项及 3 分钟 15 轮耐久通过；修复项独立复验，最终 host/ASan/UBSan 6178/0。
- [x] 总质量门禁 `--no-build`：111 PASS / 2 dirty WARN / 0 FAIL；双板独立编译通过，app 均为 `0x113ac0`，factory 剩余 72%。
- [x] 源码事实、56 文档链接、30 操作覆盖矩阵及 diff 格式通过。
- `NOT_RUN`：当前候选实物验收，未检测到 ESP32 USB 串口。编译产物仅用于本地验证，未发布或打 tag。
- 详见 [源码清理与验证报告归档](docs/archive/30-local-cleanup-verification-report.md)。

## 2026-11-05 桥接主备恢复与多设备备选

- [x] schema v14、最多三台设备、地址类型 + 地址身份、bridge wire v2 与 v13/wire v1 迁移完成。
- [x] 八组 BLE 配置事务完成；`0009` 保留主设备及共享校正，`000a/000b` 保存两个备选设备。
- [x] 最近成功优先、60 秒两轮快速恢复、失败后完整模拟输出、每 60 秒轮转定向探测和立即重试完成；自动路径不扫描。
- [x] 三设备共享校正，真实 0W 不做偏移或比例计算；两份合法 0W 样本可确认来源。
- [x] Portal 三设备列表、首选/删除/满容量替换、配置/实际来源、倒计时与模拟降级交互完成；320/1440 三设备及 320 降级截图无横向溢出。
- [x] 主备静态契约已接入 operation gate 与总质量门禁。
- [x] 初轮 host 6175/0、桥接 sanitizer/八组协议/schema 专项、full operation gate 与 3 分钟 15 轮耐久通过；清理后结果见上节。
- [x] 初轮 quality gate 111 PASS / 2 dirty WARN / 0 FAIL；WARN 仅为当时未提交工作树及跳过最近提交 whitespace 检查。
- [x] 初轮 generic-c3 与 m5stamp-c3 双板构建通过：app 均为 `0x113af0`，factory 分区剩余 72%；该轮本地 merged bin 与校验文件不覆盖清理后的源码。
- [x] 旧真机证据绑定 Git `bf32b11`，脚本对当前基线 `255f82a` 正确拒绝；随后以空证据目录完成仅本地构建，测试报告明确未收录真机证据。
- `NOT_RUN`：两台以上真实或可控 CPS 来源的主备接管。
- `NOT_RUN`：重启后最近成功设备自动连接。
- `NOT_RUN`：全部设备离线后完整模拟输出连续性。
- `NOT_RUN`：设备恢复后每 60 秒低频探测并自动切回。
- `NOT_RUN`：真实热点、下游 App、上游功率计三方共存且空闲堆保持大于 80 KiB。
- `NOT_RUN`：原值、固定偏移、比例三种校正下的真实 0W。
- 设计与步骤见 [桥接主备设计](docs/dev/28-bridge-failover-multi-device-design.md) 和 [实施计划归档](docs/archive/18-bridge-failover-multi-device-implementation-plan.md)；未经上述实物证据不得发布或打 tag。

## 2026-11-05 WiFi 配置端交互收敛

- [x] profile 草稿与已应用模式不一致时隐藏旧实时输出，保存后才恢复对应实时数据；保存失败保留草稿并可重试。
- [x] 跑步模式统一广播、速度/步频、服务列表和本机会话术语；配置段编号连续，固定配速/配速档摘要及运动按钮选中语义同步。
- [x] schema、当前和最低空闲堆读取现有真实接口，不再展示硬编码诊断值。
- [x] 320/390/1440 生产压缩 DOM、正反切换、异常恢复及视觉检查通过；quick 操作门禁通过，Host 6146/0。
- [x] 内联 74,932 bytes，较 72,386 bytes 基线增加 2,546 bytes，低于 3 KiB 增量目标及 110 KiB 门禁。
- [ ] 真实热点、手机 Safari 和配网态最低堆水位仍需实物验收；本轮未修改 API、NVS、BLE 协议或固件 C。
- 当前交互见 [技术参考](docs/dev/01-technical-reference.md)，历史设计与步骤见 [交互设计归档](docs/archive/29-wifi-portal-sport-mode-ux-design.md) 和 [实施计划归档](docs/archive/17-wifi-portal-sport-mode-ux-plan.md)。

## 2026-11-05 当前稳定性与异常覆盖

- [x] 压缩生产门户三屏宽 HTTP 异常、草稿保留、revision、丢响应/重复保存/等待超时、扫描取消和关闭重试。
- [x] Pages 实际响应匹配与 13 类事务异常；监听器释放、零未处理异常与恢复重试。
- [x] 生产 HTTP handler/cJSON ASan/UBSan：输入边界、revision、拒收/串事务、保存失败/重试和关闭。
- [x] 修复响应等待器泄漏、小数 revision、空成功结果和丢响应提示；接入操作/质量门禁与覆盖矩阵。
- [x] 最终完整专项质量门禁 110 PASS / 2 dirty WARN / 0 FAIL；双板正式配置构建、既有 Pages 布局/刷写回归通过。
- [x] full 操作门禁通过，host 6146/0、协议与运行时回归、3 分钟 17 轮核心流程耐久；最终 30 项操作矩阵校验通过。
- [x] 最终镜像通用 C3 串口、cycling/running、六组配置/NVS、双次重连、308.2 秒/258 条 CPS 耐久通过；扫描/连接/空通知失败均 0，完整原配置恢复并回读一致，独立 dirty 证据绑定镜像 SHA256。
- [ ] 真实热点、真实功率计三方共存、M5 实物、手机 Safari、按钮/LED、标准 App、掉电和真实 flash 写失败。
- [x] 修复及回归 `d3c9b8d`、板型及门禁 `4c3e6ac` 已提交推送至 main；文档治理 78 PASS / 2 dirty WARN / 0 FAIL，两份已执行计划归档。
- 详见 [稳定性异常报告归档](docs/archive/28-stability-exception-test-report.md)。最终提交远端 CI `41944208570` 已成功；未发布。

## 2026-11-04 Pages 分区与移动手册

- [x] 工具导航三分区、配置任务分组与运动类型渐进展开，保存保留其他组值。
- [x] 手机详细手册、四种按钮教学场景、播放/暂停/逐步、减少动画、实物人工自查。
- [x] `site-info.json` 独立页面构建时间与源码提交；两端页脚与正式固件发布时间分别显示。
- [x] 页面功能及刷写生命周期 36 项、站点生成 12 项、两主题六宽度交互与桥接配置保存回归通过。
- [x] 页面代码 `5305a04` 已于 2026-11-05 提交并推送。
- [x] 线上部署：Pages `41866576241` 于北京时间 2026-11-05 00:26:09 返回成功；产物与公网元数据为 `5305a04`，页脚显示构建时间 00:22。公网站点双主题手机/桌面四组合交互及 0 JS error 通过。
- [x] 基线工程 CI：`41866668168` 的压缩门户按钮超时保留历史失败；后续 `5c97e96` 的 `41867471119` 全部成功，Pages `41869049536` 部署成功。本轮稳定性异常修复仍需新提交 CI 验证。
- [ ] 实物按钮/LED、Safari 和真实功率计共存验收；教学与自查勾选不替代设备验收证据。

## 2026-11-04/05 自动优化收口

- [x] 六组配置 GATT 独立模块，通知整体快照、生命周期原子及 mailbox/门户短锁契约。
- [x] HTTP 独占共享 JSON 区，命名容量与超限错误；300 秒续期、done 重试/代次、重启取清生产回归。
- [x] 生产 GATT/通知/门户 cJSON ASan/UBSan，host 6146/0；完整质量门禁 107 PASS / 2 dirty WARN / 0 FAIL。
- [x] full 操作门禁及 3 分钟 17 轮耐久；双板独立构建通过，最终专项门禁 106 PASS / 0 FAIL（构建另有证据）。
- [x] 分层门禁、源码事实摘要、Markdown 锚点；同步当前文档，归档已完成计划，清理无构建/调用方的旧模板存储文件。
- [x] generic-c3 独立镜像启动、cycling/running、六组配置/NVS、GATT 重建、双次重连与 307 秒耐久通过；258 条 CPS，扫描/连接/空通知失败均 0，原配置恢复。
- [x] 补齐 C11 harness 的 POSIX 声明宏，本地 GCC 严格告警及 macOS ASan/UBSan 通过；后续基线 `5c97e96` 的远端 CI `41867471119` 成功。
- [ ] 热点 HTTP、真实功率计三方共存、M5 实物、Safari/手机、实体按钮/LED、标准 App 与原生浏览器授权。
- 证据见 [自动优化报告归档](docs/archive/26-automatic-optimization-report.md)；代码已分批提交推送，实际验收镜像仍绑定构建时 dirty 身份，旧候选包与旧证据保留，未发布。

## 2026-11-04 核心门户与真实功率桥接实施

- 发布门禁：代码提交与合并已获授权，v4.3.0 候选固件须用户手动验证并明确批准后才能发布。
- [x] 桥接领域、配置 schema v13、BLE 第六组及 NVS 显式编码；保留历史配置迁移。
- [x] host `6146/0`、桥接解析/校正/失效/配置往返 suite、13 个协议固定向量交叉校验通过。
- [x] 上游静态连接/订阅/DIS/重连、主循环统一输出和 revision 配置事务；生产会话与扫描 ASan/UBSan 通过。
- [x] 亮色核心门户、5 分钟显式续期、固定/机器人合并、DIS 复制及默认关闭心率；压缩页面 320/390/1440 交互通过，内联约 70.4 KiB。
- [x] 修复后 quality gate `101 PASS / 2 WARN / 0 FAIL`，full operation gate 通过，3 分钟耐久 17 轮无失败；WARN 为未提交工作区及由此跳过的历史提交 whitespace 检查。
- [x] 精简固件名称及双板正式构建；修复真机配置事务栈溢出，启动复测通过。
- [x] 固件及 DIS 标识按 `<板型>-v4.2.1` 统一；Pages 源码补齐来源与校正表单，六组保存、绑定保留及旧固件五组降级浏览器回归通过。Pages 已随 `5305a04` 部署。
- [x] 正式镜像启动、骑行/跑步、六组配置/NVS、GATT 重建、双次重连与 5 分钟耐久；302.2 秒、259 条 CPS、0 扫描/连接/空通知失败。测试后恢复原配置，报告见 `docs/archive/23-core-portal-bridge-test-report.md`。
- [ ] 配网及上下游桥接共存：macOS 热点关联 `-3900`，附近无独立真实功率计；M5Stamp 真机、Safari、物理按钮/LED 与骑行 App 人工验收未覆盖。

## 2026-10-30 v4.2.1 发布验收

- [x] host `6144/0`、全量 operation gate、clean build、generic-c3 烧录与串口启动通过。
- [x] BLE 五服务、四路通知、FTMS ERG、配置五组读写/错误事务、NVS 重启持久化、GATT 重建、广播掩码与双次重连通过。
- [ ] WiFi Portal 真机验收：经用户明确豁免；连接设备热点会中断当前发布网络，本次未覆盖。
- [ ] 物理按钮与 LED 灯效：需要人工观察，本次未覆盖。

## 阶段进度总览

| 阶段 | 内容 | 状态 | 验收 |
|------|------|------|------|
| 0 | 工程骨架（CMake/分区/sdkconfig） | ✅ 完成 | 空工程启动日志 |
| 1 | NimBLE CPS 单服务最小闭环 | ✅ 完成 | 手机搜到 BikePower 看到功率 |
| 2 | 领域层移植 + 五服务 + FTMS ERG | ✅ 完成 | 五服务通知 + ERG 收敛 + host 单测持续扩展（本轮基线 6093 断言） |
| 3 | GPIO 中断按钮 + LED 任务 + 状态机 | ✅ 代码完成（物理按钮待人工确认） | 短/中/长按 + 二次确认 + LED 各态 |
| 4 | 配置持久化（NVS load/save/migrate） | ✅ 完成 | 调功后断电重启功率由260W恢复为200W，host 单测持续覆盖 |
| 5 | WiFi 配网（radio_ctrl 共存 + AP + HTTP，设备不重启） | ✅ 代码完成（配网真机流程待人工确认） | 长按确认→配网→保存→关 WiFi 回到 BLE，BLE 全程不断 |
| 6 | 稳定性与发版（WDT/coredump/老化/tag） | ✅ 完成 | v3.0.0 已发版 |
| 7 | M5Stamp C3 适配（板型检测/SK6812/配网页面修复） | ✅ 完成 | v3.1.0 已发版 |
| 8 | WiFi/BLE 共存配网（v3.1.3） | ✅ 代码完成（真机待确认） | BLE 全程在线 + 配置实时生效 + 不重启 |
| 9 | Captive Portal + OTA 实现（v3.1.5） | ✅ 完成 | DNS 劫持自动弹配网页 + 4MB OTA 分区表 + OTA 防降级/自检回滚，真机升级降级测试通过 |
| 10 | 家庭网络配置 + OTA 在线检查（v3.1.6-v3.1.8） | ✅ 代码完成（真机待确认） | WiFi 扫描选网 + STA 连接路由器 + SNTP + HTTPS 拉 latest.json + 在线下载升级；进度反馈 + JSON/XSS 加固 + fd 耗尽修复 + 密码不回显 |
| 11 | 配网门户前后端分离（v3.2.0） | ✅ 代码完成 + 真机 BLE 自测通过 | 21 HTML handler → 15 `/api/xxx` JSON + 前端三件套 `main/web/` + `inline_static.py` 编译时内联 + `mock_server.py` 本地调试 |
| 12 | 项目结构与文档梳理（v3.2.0） | ✅ 完成 | `test/` 与 `tests/` 合并评估（不合并）+ `tests/README.md` 7 大分类重写 + `docs/INDEX.md` 补全 workflows/domain 规则索引 |
| 13 | 移除 OTA + 家庭网络 + 网页端精简（v4.0.0） | ✅ 代码完成（真机待确认） | 删 ota_downloader/ota_update/ota_version/ota_selftest + `/api/ota/*`、`/api/wifi/*`、`/api/draft` 路由与前端视图；分区表双 OTA → 单 factory（仍 4MB）；关回滚配置；门户退化为纯 BLE 参数页（方案见 [docs/archive/07-remove-ota-plan.md](docs/archive/07-remove-ota-plan.md)） |
| 14 | Windows 开发环境适配 | ✅ 完成 | `idf_common.psm1` 共享模块 + `dev.ps1` 统一入口 + `build_all.ps1`/`flash_latest.ps1` 重构去重 + Python 脚本跨平台串口探测 |
| 15 | BLE Monitor Pages + 网页固件刷写 | ✅ 已上线（双板真机刷写待确认） | GitHub Release v4.1.1 双板 merged bin 经 Actions 校验并部署；ESP Web Tools 0x0 manifest；刷写引导/主题弹窗与骑行设备过滤已完成 |

---

## 2026-10-27 Pages 全量 NVS 配置读取与修改

- [x] 新增始终可发现的自定义 BLE 配置服务，五个配置组覆盖当前 `config_data_t` 的全部 NVS 持久字段，最长负载适配 MTU 64。
- [x] 写入采用 BEGIN → 分组写入 → COMMIT/CANCEL 事务，revision 防止页面以旧快照覆盖设备上的新配置。
- [x] NimBLE host 回调只暂存配置并投递主循环；主循环在引擎副本上校验、应用和写 NVS，成功后才替换正式运行态，失败保持旧配置。
- [x] Pages 页面支持全字段读取、修改、重新读取、恢复设备值、JSON 导出、行内校验、错误摘要、保存进度和 NVS 最终结果反馈；旧固件无配置服务时保持实时监控并显示降级提示。
- [x] Profile / 广播掩码改变时等待页面断开后重建 GATT；仅设备名变化时保持连接并刷新 GAP 名称。
- [x] host `6123/0`、ESP-IDF `build-codex` 完整构建、BLE 监控静态门禁、站点生成器 7 项回归、内联 JS、桌面/375px 表单布局与 `git diff --check` 均通过。
- [ ] 真实开发板 Web Bluetooth 全量读取、事务写入、NVS 断电恢复、Profile/广播切换后重广播仍待真机验证。

---

## 2026-10-27 Pages 实时曲线增强

- [x] 曲线历史由固定最近 30 秒扩展为整次浏览器连接会话，默认全程显示，并提供 30 秒、2 分钟、10 分钟、全程窗口切换。
- [x] X 轴按会话经过时间动态增长；超过通知停更阈值的空档拆成独立线段，设备断连后仍保留曲线、统计和导出数据。
- [x] 支持鼠标、触摸和键盘逐点查看功率、踏频、心率、速度与毫秒时间；三条曲线增加不同线型和独立显隐控制。
- [x] 增加可见区间最小/平均/最大值、时长和样本数统计，以及暂停跟随、CSV 导出和二次确认清空。
- [x] 浏览器内最多保留 12 小时或 50000 个样本，长曲线绘制前执行分段与保峰降采样；JSON 报告同步携带会话历史。
- [x] 静态门禁、站点生成器 7 项回归、180 样本浏览器交互与桌面/375px 双视口检查通过；未触发真实 Web Bluetooth 授权，真机通知显示与长时会话仍待用户手动连接确认。

---

## 2026-10-27 Pages 刷写引导与骑行设备过滤

- [x] 刷写页按插线、选串口、等完成重构为三步新手流程，并补充耗时、英文状态、Erase 风险和串口排错说明。
- [x] ESP Web Tools Installing / 未选择串口网页弹窗适配信号宣言深黑锈橙主题；浏览器原生串口选择窗口保留系统外观。
- [x] Web Bluetooth 首次授权仅显示广播 CPS、HRS、CSC、FTMS 的设备；RSC 仍可在已入选设备上读取，但仅跑步设备不会进入骑行列表。
- [x] 已授权设备在 GATT 连接后再次复核运动服务，不符合骑行筛选条件时主动断开并提示。
- [x] 静态门禁、站点生成器 7 项回归、双视口浏览器检查、真实 ESP Web Tools v10.4.0 弹窗注入和项目级质量门禁均通过；本轮未触发真实 Web Bluetooth / Web Serial 授权或写入硬件。

---

## 2026-10-27 真实骑行数据模型优化

- [x] 参考 90 分 23 秒 MyWhoosh FIT 的 1Hz 功率、踏频、心率时序特征，提取秒差、自相关、功率/踏频相关和功率→心率滞后基线。
- [x] Steady/Road/ERG 功率统一改为 6-18 秒连续航点趋势 + 秒级相关扰动的双时间尺度有界模型；Road 不再逐拍独立取样，ERG 保持目标 ±5W 的相关波动。
- [x] 按 FIT 1Hz 秒差二次拟合，把快层跟随系数从 0.65 调到 0.70；默认 ±50W 总边界不变，固定种子秒差 P95 从 11W 提高到 12W，AC1 从 0.960 调整到 0.955。
- [x] 踏频增加与功率偏移的弱耦合，仍严格遵守用户配置的浮动幅度。
- [x] 联动心率增加 8 秒上升、15 秒下降的负荷功率滤波，以 85% 阈值心率为锚点压缩映射幅度，并增加 ±7bpm、30-90 秒连续独立游走。
- [x] 新配置默认浮动调整为功率 ±50W、踏频 ±8rpm；schema v12 仅把仍等于历史默认 ±5W 的功率浮动迁移为 ±50W，其他用户自定义值不覆盖。
- [x] 真机启动以 `esp_random()` 播种领域 RNG；host 仿真显式固定种子以保持可复现。
- [x] 新增 FIT 固定基准提取/复验、16 种子统计回归、24 小时等效快照、极值/退化/模式切换和 1Hz 抖动/丢样/重复保持仿真，以及 v11 历史默认/用户自定义迁移回归，当前 6093 断言通过。
- [x] 调研 SmartSpin2k、qdomyos-zwift 等开源实现，只独立借鉴加速仿真、时序压力和边界场景方法，未复制 GPL 源码。
- [x] 完整验证通过：Host 6093/0、ASan/UBSan 6093/0、full operation gate、3 分钟核心流程 6 轮耐久、ESP-IDF build、quality gate 99 PASS / 0 FAIL；固件 `0x116410`，factory app 分区剩余 71.95%。
- [x] generic-c3 完成烧录、启动、cycling 五服务/DIS、四路 1Hz 通知、FTMS ERG 与双次重连；连接压力 A/B 将广播间隔从 500ms 缩短到 100ms 后连续 7 轮无失败。
- [x] generic-c3 保留旧 NVS 升级后确认 `sv=12/pfloat=50`；90 秒 steady CPS 为 `226-303W`、`258.7±22.4W`、秒差 P95=`12W`，修复前仅 `258-265W`、标准差 `2.2W`、秒差 P95=`1W`。
- [ ] m5stamp-c3、running profile、WiFi/BLE 共存、标准客户端、物理按钮/LED 和设备长时运行仍待真机验证。

---

## 2026-10-22 P0 协议与会话稳定性收口

当前工作区已完成源码修复与离线门禁，尚未形成新的双板真机验收结论：

- [x] CPS/CSC、FTMS Bike/Treadmill、RSC/HRS 统一经生产 `ble_payload_codec` 编码；独立 JSON golden vectors 同时验证 C encoder 与 Python parser。
- [x] RSC 距离单位修正为 0.1m，RSC Feature 修正为 2 字节 `0x0007`；FTMS Treadmill flags 修正为 `0x0504`。
- [x] 跑步 Start/Stop/Reset 接入非持久化 running 会话；暂停归零瞬时运动量并冻结距离/用时，Reset 清累计量且保持运行/暂停态。
- [x] ERG 改为非持久化会话；设定/清除目标不污染基础功率，持久化映射统一由 `config_store_from_engine()` 规范化，旧 NVS ERG 值加载时回退 steady。
- [x] WiFi 完成通知增加 pending latch 与可确认回调，主循环可靠消费，错误态退出仍统一幂等清理 HTTP/DNS/SoftAP。
- [x] 无设备门禁增加控制点接纳/标准 Status 契约、双次同设备重连、running 四阶段、profile-aware fake harness 与 WiFi done 静态契约；真机 profile harness 测试时强制 mask=7 并恢复原 profile/mask 与完整 running 持久配置，running 自测按四阶段逐 opcode indication + 多样本严格判定。
- [x] 整合后执行完整 `quality_gate.py`：81 PASS、2 个预期 dirty-worktree WARN、0 FAIL；包含 `idf.py build`、5892/0 host 断言与全部离线协议/harness 门禁。
- [ ] generic-c3 与 m5stamp-c3 分别执行 cycling、running `--control`、双次独立重连、广播开关、配网退出和标准客户端验证；结果写入当前 Git ID 对应证据。

历史 release/tag 的 PASS 只说明当时固件，不覆盖上述当前工作区。离线 vectors 与 fake harness 也不能替代 NimBLE GATT 和物理链路验收。

---

## 第七轮 P0 真机验收清单（当前交付口径）

本清单用于交付前集中跟踪“代码/自动化已就绪”和“仍需人工真机确认”的边界。未勾选项不得在发版说明中标为已完成；物理按钮、LED、系统级 Captive Portal 弹窗和浏览器真机刷写保留人工确认（P1，不阻塞发版）；72h 老化降级为可选的长期观察项，发版阻塞项为 5 分钟设备耐久 `soak_5min`。

### 就绪交付物

- [x] 固件版本统一为 `v4.1.1`，DIS 固件字段与门户展示包含板型、版本号、稳定版、修复版和最后 Git 短提交 ID，`tests/ble_selftest.py` 会校验厂商/型号/固件三字段。
- [x] 普通配网链路走 `radio_ctrl` + coex 共存：长按二次确认进入配网，BLE 默认不停，保存或超时后关闭 WiFi 原地回 `ST_BLE_ACTIVE`。
- [x] 配网门户路由与前端校验已具备自动化覆盖：`tests/stage5_portal_test.py`、`tests/check_portal_structure.py`、`tests/check_portal_js.py`。
- [x] Captive Portal DNS 与 10 个系统探测端点已实现：Android/Chrome、iOS/macOS、Windows、Firefox、Kindle 探测路由统一 303 到首页，并注册 404 兜底覆盖未知探测路径。
- [x] 核心数值可配置已就绪：固定/配速机器人模式分段切换、功率/踏频双时间尺度动态、心率锁定/二阶联动，均经 `/api/config` 持久化到 NVS。
- [x] 配网入口交互已补强：设备名铅笔编辑、保存成功强反馈、不关闭 WiFi 时可继续修改。
- [x] 配置导入/导出基础能力已落到领域层：`config_store_serialize` / `config_store_deserialize` 支持 JSON 往返、缺字段默认值和范围夹紧。
- [x] Release 产物标准化脚本已就绪：`scripts/build_all.sh` 可生成 `<板型>-v<版本>.bin` merged bin、SHA256、manifest；Git ID 留在 manifest。脚本不自动打 tag、不创建 GitHub Release。
- [x] 自动化门禁入口已就绪：`tests/check_config_consistency.py` 与 `scripts/tools/quality_gate.py` 覆盖配置一致性、host 单测、构建和静态检查聚合；`tests/operation_gate.py --level full` 已接入 release 产物门禁和核心流程耐久。
- [x] 稳定交付证据链已接入：`scripts/tools/device_acceptance.py` 统一记录真机自动项与人工项，`operation_gate.py --level device` 可写入自动结果，正式 GitHub 发布要求当前版本与 Git ID 的 P0 证据全部通过。
- [x] Config Service 真机 P0 门禁已接入：五组全量读取、事务拒绝路径、五组修改、NVS 重启持久化、广播掩码触发 GATT 重建和 `finally` 原配置恢复由 `tests/ble_config_e2e.py` 自动验证。
- [x] 历史 generic-c3 真机自动化记录：v4.1.1 release 固件曾通过启动、骑行 BLE 与一次连接/断开，详见 `CHANGELOG.md` 的“v4.1.1 通用版真机验收”。该记录不覆盖 2026-10-22 当前工作区；新协议、跑步会话、双次重连、配网门户、广播开关、物理按钮/LED 和 m5stamp-c3 均须按当前 Git ID 重新验收。

### 待人工确认（P0）

- [ ] 按钮短按：短按一次后串口出现 `短按 功率-20W`，BLE 通知功率同步下降 20W。
- [ ] 按钮长按调功：steady 模式下按住约 1s，串口出现多次 `adjust`，功率按 20W 步进上升。
- [ ] 按钮长按确认：按住 ≥2s 松开后出现 `长按2秒，LED快闪等待二次确认`，LED 进入确认快闪。
- [ ] 二次确认进入配网：确认窗口内再按一次，串口出现 `二次确认，进入WiFi配网模式`，设备开放 `BikePower-XXXXXX` 热点。
- [ ] 确认窗口超时：不二次按键等待 3s，串口出现 `确认窗口超时` 并回到 BLE 活跃态。
- [ ] LED 灯效人工观察：通用板广播慢闪/连接常亮/确认快闪；M5Stamp C3 蓝色慢闪/绿色常亮/黄色快闪。
- [ ] 配网真机流程：手机连接 `BikePower-XXXXXX` 热点，访问 `192.168.4.1`，切换固定/配速机器人模式、修改功率/踏频/心率/浮动幅度/设备名并保存，确认 BLE 保持在线且参数实时生效。
- [ ] 配网关闭流程：点击“保存并关闭 WiFi”后 5s 收尾退出，HTTP/SoftAP/DNS 停止，设备不重启并回到 BLE。
- [ ] 配网超时流程：当前 300s 无续期自动关闭 WiFi，回到 BLE，串口无异常重启。
- [ ] Captive Portal 多系统弹窗：iOS、Android、Windows 分别连接 `BikePower-XXXXXX` 热点后能自动弹出配网页；不弹窗时手动访问 `192.168.4.1` 仍可配网。
- [ ] Captive Portal 生命周期：退出配网后串口确认 DNS 任务停止，不再响应劫持。
- [ ] 72h 老化：长时间运行无 coredump、无 WDT、无堆持续下降；建议周期性跑 `tests/ble_selftest.py` 和 `tests/stage5_portal_test.py` 采样。

上述未完成项继续保持待验收状态。执行时按板型写入 `tests/reports/device-acceptance-<板型>.json`；`NOT_RUN` 不视为通过，正式发布前必须对**参与发布板型**运行 `python3 scripts/tools/device_acceptance.py validate --strict --file <证据文件>`（P0 自动项为串口启动、BLE 全量配置读写与 NVS 持久化、骑行 BLE、重连、5 分钟耐久；跑步/门户/广播与人工项为 P1 不阻塞）。
- [x] Release tag：`v4.1.1` 已创建并推送，指向提交 `a9f127c`。
- [x] GitHub Release `v4.1.1` 已完成原样迁移：10 个顶层附件、双板固件及总包 SHA256、ZIP 结构和历史 manifest 记录均已复核；历史总包只有 generic-c3 证据，不冒充 m5stamp-c3 真机验收。

---

## 阶段3 完成情况（当前）

### 已实现

| 模块 | 文件 | 说明 |
|------|------|------|
| 按钮 | [main/button.c](main/button.c) | GPIO9 ANYEDGE 中断 → 信号量唤醒 button_task → 去抖/计时/自动重复 → app_queue |
| LED | [main/led.c](main/led.c) | GPIO12 独立任务，OFF/SLOW(1s)/SOLID/FAST(200ms) 四态 |
| 状态机 | [main/app_state.c](main/app_state.c) | 7 态枚举，消费按钮/连接事件，调功 + 二次确认窗口 + LED 驱动 |
| 事件 | [main/app_events.h](main/app_events.h) | BTN_DOWN/REPEAT/UP + CONN_CHANGED |
| 主循环 | [main/app_main.c](main/app_main.c) | 事件队列 drain + 50ms 快照 + 连接轮询 + TWDT 喂狗 |

### 按钮语义（与 MicroPython 行为一致）

| 操作 | 时长 | 动作 |
|------|------|------|
| 短按 | <500ms | 功率 -20W |
| 长按调功 | ≥500ms | 每 200ms 功率 +20W（仅 steady 模式） |
| 长按确认 | ≥2000ms 释放 | 回滚本次自动调功，进入确认窗口（LED 快闪） |
| 二次确认 | 窗口内再按 | 通过 `wifi_trigger` 回调触发 WiFi 配网 |
| 窗口超时 | 3000ms | 取消，恢复 BLE_ACTIVE |

### 真机验证（已通过）

- 三任务启动：LED/STATE/BTN 日志正常，state=ST_BLE_ACTIVE
- BLE 连接事件驱动状态机：连接 `connected=1`，断开 `connected=0`
- 空闲堆 220KB

### 待人工确认（需物理操作）

- [ ] 短按一次 → 串口出现 `短按 功率-20W`
- [ ] 按住 1s 松开 → 串口出现多次 `adjust` 且功率上升（steady 模式下）
- [ ] 按住 ≥2s 松开 → `长按2秒，LED快闪等待二次确认`，LED 快闪
- [ ] 快闪窗口内再按 → `二次确认，进入WiFi配网模式`，进入阶段5配网链路
- [ ] 不按等待 3s → `确认窗口超时`
- [ ] LED 灯效：广播慢闪 / 连接常亮 / 确认快闪

---

## 阶段4 完成情况

### 已实现

| 模块 | 文件 | 说明 |
|------|------|------|
| 配置 schema | [components/bikepower_domain/config_store.c](components/bikepower_domain/config_store.c) | 纯 C，defaults/validate（逐字段越界夹紧）/migrate（版本不匹配重置默认），可 host 单测 |
| NVS 桥接 | [main/nvs_store.c](main/nvs_store.c) | namespace=bikepower 短key，load（缺失/版本不匹配用默认并回写）+ save（脏标记落盘） |
| 主循环接入 | [main/app_main.c](main/app_main.c) | 启动 load + clear_dirty，10s 心跳脏标记落盘 |

- NVS namespace `bikepower`，schema v12；短 key 包含 `sv`/`power`/`cadence`/`mode`/`hr`/`hashr`/`pfloat`/`cfloat`/`hrfloat`/`pstep`/`weight`/`ftp`/`thr_hr`/`ride`/`cwkglo`/`cwkghi`/`cname`/`sport`/`bmask`/`rspeed`/`rpacef`/`rcad`/`rcadf`/`rmode`/`rpacer`/`rplo`/`rphi`/`rcname`/`devname` 以及 `led*` 场景配置。v11 中仍为历史默认 `pfloat=5` 的设备会迁移到 `pfloat=50`，其他自定义值保持不变。
- 旧 MicroPython JSON 配置不迁移，首刷重置为默认

### 真机验证（已通过）

- 首刷启动用默认值并回写：`p=260W c=90RPM mode=0 hr=150 w=70 ftp=300 thr=190 ride=0`
- 短按 3 次（每次 -20W）→ 等待落盘 → 断电重启 → 功率恢复为 `p=200W`，证明持久化生效
- 当时 host 单测 5841 断言全过（阶段 4 历史记录）；2026-10-22 本轮基线为 5892 断言，最终提交以最新完整执行结果为准。

---

## 阶段5 完成情况

### 已实现

| 模块 | 文件 | 说明 |
|------|------|------|
| 射频控制 | [main/radio_ctrl.c](main/radio_ctrl.c) | 唯一 WiFi/BLE 射频入口；配网走 coex 共存（BLE 不停），共存失败才降级为停 BLE 兜底 |
| 配网门户 | [main/wifi_portal.c](main/wifi_portal.c) / [main/web/](main/web) | esp_http_server（SoftAP 由 radio_ctrl 启动）；前端三件套 `main/web/` 由 `scripts/inline_static.py` 编译时内联到固件；C 侧仅保留静态首页、`/api/xxx` JSON、Captive Portal 探测路由和 404 兜底 |
| 状态机接入 | [main/app_state.c](main/app_state.c) | ST_WIFI_CONFIRM → ST_WIFI_CONFIG，经 `wifi_trigger` 回调触发 radio_ctrl |

- 超时方案：当前 300s（`WIFI_SHUTDOWN_MS`）无续期自动关闭 WiFi 回到 BLE，保存并关闭后 5s 收尾再退出配网
- 前端每秒轮询 `/api/time` 显示剩余时间，`/api/renew` 续期；`/api/mem_stats` 返回堆内存 JSON，`/favicon.ico` 返回 204
- 配网表单可改：功率/踏频/心率/模式/体重/FTP/阈值心率/配速机器人/设备名，保存后写入 power_engine + NVS

### 待人工确认（需配网真机流程）

- [ ] 长按 + 二次确认 → 进入配网，手机连 `BikePower-XXXXXX` 热点
- [ ] 浏览器访问 `192.168.4.1` → 修改参数 → 保存并关闭 WiFi → BLE 保持/恢复在线且参数生效
- [ ] 300s 无续期 → 自动超时关闭 WiFi 回到 BLE
- [ ] 连上热点后跑 `python3 tests/stage5_portal_test.py` 校验 HTTP 路由（首页、`/api/state`、`/api/time`、`/api/config`、`/api/renew`、`/api/close-wifi`、Captive Portal 探测与 404 兜底）

---

## 阶段6 完成情况

### 已实现

| 项 | 文件 | 说明 |
|------|------|------|
| Task WDT 覆盖 | [main/app_main.c](main/app_main.c) / [main/led.c](main/led.c) | app_main 主循环与 led_task 均 `esp_task_wdt_add(NULL)` + 周期 `esp_task_wdt_reset()`；IDLE 任务由 `CONFIG_ESP_TASK_WDT_CHECK_IDLE_TASK_CPU0` 监控 |
| 低内存监控 | [main/app_main.c](main/app_main.c) | 心跳检查空闲堆：低于 `HEAP_WARN_BYTES`(80KB) 告警，低于 `HEAP_CRIT_BYTES`(20KB) 严重告警 |
| Coredump | [partitions.csv](partitions.csv) / [sdkconfig.defaults](sdkconfig.defaults) | 新增 `coredump` 分区（64KB @ 0x1d0000），ELF 格式写 flash，CRC32 校验 |

- button_task 为中断驱动、空闲时无限阻塞等唤醒，**刻意不订阅 WDT**（订阅会在无按键 5s 时误复位）
- 阈值常量集中在 [main/bikepower_config.h](main/bikepower_config.h)：`HEAP_WARN_BYTES` / `HEAP_CRIT_BYTES`

### 待人工确认（需真机 + 不可逆操作）

- [ ] 72h 老化测试：长时间运行无 coredump、无堆持续下降（跑 `tests/stage5_portal_test.py` / `ble_selftest.py` 辅助）
- [x] 发版前 `sdkconfig.defaults` 日志级别改 `CONFIG_LOG_DEFAULT_LEVEL_WARN`（已设为 WARN）
- [x] DIS 固件版本号与 `FIRMWARE_VERSION` 同步确认（generic-c3 真机 `ble_selftest.py 8` 已校验厂商/型号/固件三字段）
- [x] `v4.1.1` tag 已创建并推送
- [x] GitHub Release 附件完整性复核（10 个顶层附件、三组 SHA256、ZIP 与 manifest）

---

## 阶段7 完成情况（v3.1.0）

### 已实现

| 模块 | 文件 | 说明 |
|------|------|------|
| 板型检测 | [main/board_detect.c](main/board_detect.c) | 运行时自动检测通用 ESP32-C3 或 M5Stamp C3（GPIO3 电平判断：M5Stamp 按钮上拉读高，通用板悬空下拉读低） |
| SK6812 LED | [main/led.c](main/led.c) | M5Stamp C3 使用 GPIO2 RMT bytes encoder 驱动 RGB LED，颜色映射：蓝=广播/绿=连接/黄=确认 |
| 按钮适配 | [main/button.c](main/button.c) | 引脚改为运行时 `board_btn_pin()` 获取，M5Stamp 用 GPIO3 |
| 配网修复 | [main/wifi_portal.c](main/wifi_portal.c) | 修复 `syncMode()` 多余 `}` 导致 JS 语法错误，模式切换恢复正常 |
| host 单测修复 | [components/bikepower_domain/hr_model.c](components/bikepower_domain/hr_model.c) | 添加 `M_PI` 兼容定义，host 单测编译通过 |

### 真机验证（已通过）

- 板型检测：`自动检测板型：M5Stamp C3（GPIO3=1）`
- SK6812 RGB LED：蓝色慢闪（广播）/ 绿色常亮（连接）/ 黄色快闪（确认）
- BLE 五服务 + FTMS ERG：正常
- 空闲堆：173KB（> 80KB 阈值）
- 配网页面模式切换：三段切换正常
- host 单测：581 通过，0 失败

---

## 阶段9 完成情况（v3.1.4 Captive Portal + OTA 规划）

### 已实现

| 模块 | 文件 | 说明 |
|------|------|------|
| Captive Portal | [main/captive_portal.c](main/captive_portal.c) / [main/captive_portal.h](main/captive_portal.h) | 自研轻量 DNS 服务器（UDP 53 劫持所有 A 查询返回 192.168.4.1）+ OS 探测端点 303 重定向 handler |
| DNS 生命周期 | [main/radio_ctrl.c](main/radio_ctrl.c) | AP 启动后启动 DNS，退出配网时停止（captive_portal_start_dns / captive_portal_stop_dns） |
| 探测端点路由 | [main/wifi_portal.c](main/wifi_portal.c) | 注册 10 个 OS 探测端点（/generate_204、/hotspot-detect.html、/ncsi.txt 等），统一 303 重定向到首页 |
| 分区表 | [partitions.csv](partitions.csv) | v4.0.0 起改为单 factory（3.875MB），仍 4MB Flash（阶段 9 时为 ota_0/ota_1 双 OTA 布局，已随 OTA 移除废弃） |

> 注：本阶段的在线 OTA（4MB 双 OTA 分区 + 回滚 + HTTPS 下载）已于 **v4.0.0 整体移除**，详见阶段 13 与 [docs/archive/07-remove-ota-plan.md](docs/archive/07-remove-ota-plan.md)。以下 Captive Portal 部分仍然有效。

### 覆盖的 OS 探测端点

Android/Chrome、iOS/macOS、Windows、Firefox、Kindle 共 10 个端点，统一 303 重定向触发系统自动弹出 Captive Portal 窗口。

### 资源占用

- DNS 任务栈 3072 字节 + UDP 缓冲 512 字节（栈上）
- 固件增量 ~2KB
- 配网态空闲堆仍 >80KB 告警线

### 待人工确认（需真机验证）

- [ ] iOS 连上 BikePower-XXXXXX 热点后自动弹出配网页
- [ ] Android 连上后自动弹出配网页
- [ ] Windows 连上后浏览器提示需登录
- [ ] 不弹窗时手动访问 192.168.4.1 仍可配网（降级兼容）
- [ ] 退出配网后 DNS 任务已停止（串口日志）
- [ ] 从旧双 OTA 分区切到当前单 factory 分区时需 `esptool.py erase_flash`；当前仍是 4MB Flash。

### OTA 实施（v3.1.6 引入，v4.0.0 已移除）

在线 OTA（家庭 WiFi + SNTP + HTTPS 拉 `latest.json` + 流式 `esp_ota_write` + 自检回滚 + 防降级）曾在 v3.1.6~v3.1.8 实现，已于 **v4.0.0 整体移除**（连同家庭网络配置与双 OTA 分区表）。移除范围与理由见阶段 13 与 [docs/archive/07-remove-ota-plan.md](docs/archive/07-remove-ota-plan.md)。当前固件升级走电脑端网页烧录：项目自建 GitHub Pages 已上线，临时不可用时可使用 `https://easyhey.com/?firmware=MOD220` 备用入口；手机端不支持烧录。分区表变更场景仍需 `erase_flash`。

---

## 已知限制 / 注意事项

- ESP-IDF 已升级至 v5.5.4（修复了 NimBLE host 潜在断连问题；工具链 esp-14.2.0_20260121）。
- WiFi/BLE 共存：配网期间 BLE 保持在线（`CONFIG_ESP_COEX_SW_COEXIST_ENABLE`），仅资源初始化失败时降级为停 BLE + 重启（见 [.trae/rules/wifi-ble-mutex.md](.trae/rules/wifi-ble-mutex.md)）
- 物理按钮/LED 灯效需人工确认，自动化测试只能覆盖 BLE 连接驱动的状态迁移
- 配网门户动态测试（stage5_portal_test.py）需本机连 BikePower-XXXXXX 热点；本机不能切换 WiFi 时改用 `tests/mock_server.py` 本地调试，或换另一台机器执行
- `test/` 与 `tests/` 目录职责不同不合并（评估结论见 [tests/README.md](tests/README.md) 第六章）：`test/` 放 ESP-IDF 约定的 host 单测（纯 C），`tests/` 放所有 Python/Shell 设备测试与静态门禁
- P0 协议与可靠性修复设计见 [归档规格](docs/archive/14-top5-protocol-stability-design.md)，历史优化清单见 [复审归档](docs/archive/19-project-review-and-optimization.md)。修复实现已完成，硬件和人工验收按当前镜像证据判定，不把自动化全绿等同于全部验收完成。
- GitHub Release、Actions 和 Pages 已收敛为单一链路；v4.1.1 双板固件在线 SHA256 与 manifest 已自动复核，generic-c3 / m5stamp-c3 浏览器真机刷写仍待确认。
- `tests/ble_config_e2e.py` 会在中途写入测试用覆盖名（如 `BP_E2E`）；一旦后续重连失败，可能停在测试名下（2026-11-14 复现两次）。已加部分兜底（2026-11-14）：恢复失败时做一次硬复位 + 有界重连后重试（最多两轮），仍失败则错误信息提示改用 `--address` 指定设备或 `erase_flash` 重烧；无人值守前仍建议带 `--address`。
- Windows 中央独占链路：断开后设备停止广播且不自动恢复（需硬复位），本机 WinRT 无法闭合 `ble_config_rw` 的重连判据；LE-only 设备也不会出现在系统「添加设备」列表，配对需走应用内配对或代码侧 `pair()`（Just Works，无需输入）。
- **Windows 刷机后连不上的用户解法（已实测并写进 Pages/手册）**：连接能建立但首个 GATT 读即 `Unreachable` 时，在“设置 → 蓝牙和设备 → 设备”删除这台 `BP_xxxx` 后回 Pages 重新扫描连接即恢复；只删目标设备，不清空全部配对、不整片擦除。页面落点 `tools/web/ble-connection-help.js`（`staleBond` 分类）、手册第 14 章顶部说明与 `docs/user/02-user-manual.md`。
