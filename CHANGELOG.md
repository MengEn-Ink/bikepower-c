# 更新日志

本项目遵循 [SemVer](https://semver.org/lang/zh-CN/)。版本号格式 `vMAJOR.MINOR.PATCH`。

## [未发布] - 2026-12-17

### 变更摘要
- ESP-IDF 基线同线升级（2026-12-20）：由 v5.5.4 升级至 v5.5.7（2026-12-16 发布的安全补丁版），本地使用官方发布包 `esp-idf-v5.5.7.zip`（SHA256 `78d69164…d6709`）并执行 `idf_tools.py install --targets=esp32c3`（riscv32-esp-elf `esp-14.4.0_20261030` 等，构建工具链由 `esp-14.2.0_20260121` 升级）。同步更新 `CMakeLists.txt`、`sdkconfig.defaults` 注释、README、技术参考/固件安全文档与三张 SVG 配图、源码头注释与启动日志（`idf=v5.5.7`）、构建/刷写脚本与 `quality_gate.py` 的默认 IDF 路径、`ci.yml` 缓存键与克隆分支、`.trae` 规则与记忆；CHANGELOG 历史条目与 `docs/dev/08`、`09` 历史报告保留原版本记录。干净默认配置相对 5.5.4 新增 31 个符号：NimBLE 行为默认 `BT_NIMBLE_SMP_HARDENED_REPAIRING=y`、`BT_NIMBLE_SMP_REMOVE_BOND_ON_PAIR_FAIL_AS_CENTRAL=y`、`BT_NIMBLE_STORE_OVERFLOW_RR=y`（绑定存储满时轮换替换）、`BT_NIMBLE_DEFER_CONN_EVENTS_UNTIL_CONNECT=y`、`BT_BLE_HOST_ALLOW_SUB_SPEC_MIN_CONN_INT=y`、`BT_CTRL_BLE_MIN_CONN_INTERVAL_ENABLE=y`、`BT_NIMBLE_SVC_DIS_IEEE/UDI=y`（应用自建 DIS 表，不调用 NimBLE 内置 DIS）；GATT 缓存上限默认由 64 收紧为 `MAX_SVCS=8 / MAX_INCL_SVCS=8 / MAX_CHRS=58 / MAX_DSCS=58`（本固件活动服务最多 7、特征约 46，仍在上限内但余量收窄，后续增服务/特征前须复核）；PHY 校准默认改为 full（`ESP_PHY_CALIBRATION_MODE 0→2`）；移除 `BT_NIMBLE_CRYPTO_STACK_MBEDTLS`、`BT_BLE_LOG_UHCI_OUT_ENABLED`。未修改共享 IDF。验证：`idf.py build`（5.5.7，由 `sdkconfig.defaults` 生成的干净通用板配置）与 M5Stamp 变体编译均通过，`bikepower-c.bin` 1,273,392 字节（对照 5.5.4 干净通用板 1,206,368 字节，+67,024 字节/+5.6%，含编译器与 NimBLE 新默认）；host 单测经 w64devkit（GCC 14.x）重建后 `test_domain` 6273 通过/0 失败，桥接/主备/遥测三套 host 回归通过；`quality_gate.py --level docs` 53 PASS/2 WARN/0 FAIL、Badcase 0、配置一致性 276/0、版本一致性 0 不一致、GitHub 工作流契约通过、维护工具回归 5 项通过；全量门禁最终 60 PASS/2 WARN/0 FAIL（2 WARN 为工作区未提交与跳过 HEAD whitespace 检查）：`test_ble_standard_contract.py`（FTMS 特征/控制、广播、多客户端、跑步通知）与 `test_control_delivery.py`（控制点、CCCD、生产 mailbox）在 Windows 下改用 `zig cc`（ziglang 0.17.1，clang 前端 + `-fsanitize=address,undefined`）作为 `cc` 编译运行，全部通过，此前 mingw `cc` 不支持 ASan/UBSan 的失败已消除；推送后 GitHub Actions CI 结论 success；`ci.yml` 的 `quick-harness` 新增「BLE contract and mailbox regression」步骤，在 ubuntu 上运行这两项回归（提交 `dc2ed84` 的 CI run 50637056722 四个 job 全 success，新步骤通过），后续不再依赖本机 sanitizer 工具链。真机复验（2026-12-21 00:00–00:13，COM205 通用板，BLE 地址 `10:20:BA:CC:3A:EE`）：先全量备份旧 5.5.4 固件（`build/device-audit/flash-before-idf557.bin`，4MB，SHA256 `8bd6c12a…b6fa`），再写入 5.5.7 的 bootloader/分区表/app（app 1,273,392 字节，esptool 哈希校验通过，保留 NVS；回读 app 描述 `ver=4.5.3`、`idf_ver=v5.5.7-dirty`、构建日期 Dec 20 2026）。115200 串口启动仅 ROM 日志、无 panic；复位到 BLE 广播中位约 1.17s（3 次 0.64/1.17/1.81s，受广播间隔量化）。`ble_selftest.py --control`（绑定→五服务/DIS/FTMS 特征与范围→订阅→ERG 200W 收敛 199W→Stop/Pause）全部通过；`ble_config_e2e.py --reset-method rom`（八组配置、stale/CANCEL/不完整/非法值、revision 2、重启 NVS、GATT 重建重广播并恢复原配置）通过，重建/恢复后首次重连各偶发一次失败、第 2 次连接成功（与 5.5.4 基线相同的重试形态）；`device_soak_5min.py --duration 120 --interval 15` 4 轮/123.8s、0 扫描失败/0 连接失败/0 空轮、累计 CPS 通知 60 条；随后 10 分钟长时耐久 `--duration 600 --interval 15` 20 轮/619.4s、0 扫描失败/0 连接失败/0 空轮、累计 CPS 通知 305 条，均判定通过。仍未覆盖：绑定满 4 个后轮换替换（需多个独立客户端身份）、WiFi SoftAP 长按配网与共存（物理按钮不可自动触发）、M5Stamp 实物板（仅编译通过）。
- 刷写流程收敛为一键操作（2026-12-20）：`prepare_web_flash_site.py` 生成的 manifest 默认 `new_install_prompt_erase: false` 并改用精简显示名 `BikePower C 通用版` / `BikePower C M5Stamp 版`；`flash-session.js` 强制默认整片清除并传入 `autoStart`；`flash-dialog.js` 自动跳过 ESP Web Tools 列表页与确认刷写页、隐藏串口日志入口、按阶段显示标题（正在连接开发板 / 正在清除数据 / 正在刷写固件 / 正在校验并重启），仅失败页保留排障说明与“关闭并排障”，成功页 2 秒自动关闭。刷写页删除 4 步向导与独立成功弹窗/衔接聚光灯，改为折叠“刷写前检查”、进入即自动预下载校验、唯一主按钮“一键刷写 vX.Y.Z”与“将清除设备配置与蓝牙绑定”提示，完成后只显示页内成功卡片（3 秒后“连接蓝牙设备”/“稍后”）；亮暗主题视觉沿用 Pages 暖纸/暖黑令牌。
- Pages 主题深化与任务导航（2026-12-20）：对照 AI Hero 深化暖纸 / 墨金主题层级，新增 `--band` / `--accent-panel` / `--accent-line` / `--ring` 令牌与按主题取色的焦点环；首页视频后新增“你现在想做什么？”五入口任务导航（刷写 / 实时监控 / 设备比对 / 手机配网 / 完整手册），BLE 任务先走连接门再直达目标工具；平台条与任务区改为整幅分段带，功能卡片、视频章节与平台卡片收平为 1px 细线 + 12px 圆角平面表面，功能区标题放大并平衡换行；新增四栏站点地图页脚与“跟随系统主题”；离线手册正文、代码与章节折线分隔同步润色；设备配网页中性表面与品牌色对齐 Pages 暖纸 / 暖黑，保留系统字体与语义色。验证：92 项 Node、21 个浏览器入口、BLE 静态门禁、离线手册与手机演示来源同步、docs 门禁通过。
- 配图与文档编号整理（2026-12-19）：重绘 `architecture`、`main-loop-flow`、`button-led-state`、`hardware-pinout`、`rf-wifi-flow` 五张 SVG 为暖纸、墨黑、琥珀金主题；`docs/dev` 编号收敛为 `01–09`，离线手机手册改为 `docs/user/04-mobile-guide.html`，同步 README、PROGRESS、AGENTS、文档索引、脚本与测试引用。
- README 视觉重做（2026-12-19）：新增亮/暗双主题横幅 `docs/images/readme-banner-light.svg` 与 `readme-banner-dark.svg`，以暖纸、墨黑与琥珀金对齐 Pages 视觉语言；README 重构为信号、能力、硬件、使用、开发、文档地图与运行边界八个章节，补充 CI/版本徽章、主题横幅、高密度事实表与页面入口。
- 二次严格清理（2026-12-19）：按“删除一半文件且不影响项目运行”复核主分支，跟踪文件 571→285（-50.1%）；删除历史归档/wiki/design、过时开发文档与截图、AI 工具模板/环境、设备与真机专项脚本、虚拟板/串口守护/重复构建入口及无用测试依赖；保留固件运行代码、设备门户、Pages 站点、刷写 Skill、核心 host/网页/文档门禁；同步 README、AGENTS、PROGRESS、INDEX、技术参考与规则，修复构建/刷写/发布脚本断链，并完成配置一致性、文档门禁、C host、Node 与 21 个 Playwright 浏览器入口回归。
- 源码卫生与目录整理（2026-12-19）：删除 102 个不再需要的文件——设计方向验证截图、参考图、旧原型与历史截图，`docs/images/configuration-before-*.png`，`tests/logs/_probe_*.py` 一次性探针，`scripts/tools/update_4_3_3_evidence.py` 旧证据脚本；`design-demos/bikepower-ui/` 整体迁入 `docs/design/` 并补 `docs/design/README.md` 索引，同步 README、docs、脚本、测试与 `.trae/rules` 路径；`docs/dev/72-pages-listing-share.md` 归档为 `docs/archive/31-pages-listing-share.md`；`docs/INDEX.md` 补 71/73 与设计资料入口；本地清掉 `.DS_Store` 与 46 MB 生成报告 `tests/reports/`。
- 领域修复（2026-12-19）：修复跑步里程逐拍累积误差（余数进位）、超大调功/踏频增量整型溢出、超长设备名重复置脏；设备分析共享 CPS 解码，截断记录不提交部分结果，FTMS 正确跳过能量字段读取心率，样本计数饱和；配置导入跳过整段空白。
- 网页曲线光标（2026-12-19）：长会话光标改为有界索引查询，不再复制可见窗口历史；保留时间窗口、键盘交互与 CSV 数据。新增基准 `test/bench_json_normalize.c` 与回归 `tests/test_trace_cursor.cjs`，见[工程复核](docs/dev/78-performance-boundaries.md)。
- 验证（2026-12-19）：领域 6273/0、控制 mailbox 回归、Badcase 门禁、页面审计/门户输入/门户恢复浏览器回归、曲线光标回归与 ESP-IDF 构建通过（`bikepower-c.bin` 1,206,224 字节）；本轮未做实板验收。
- Pages 使用演示视频重制与文案统一（2026-12-18）：演示视频保留深色 PCB 示意板并重绘质感（金属渐变按钮帽、金色焊盘、丝印 RST / BOOT、LED 光晕、柔光舞台背景），板子放大并收紧取景；按钮章节新增 210px BOOT 按钮放大操作区并高亮按压；全站与视频文案统一“BOOT 按钮调整功率 / RST 重启按钮 / 长按开启热点”，去掉“调功”“操作键”“复位键”等缩写与旧称；手机设置流程改为连接热点后配置页自动弹出，只有未弹出时才提示手动输入 `192.168.4.1`；用豆包 TTS 3.0 · 云舟 3.0（语速 1.5）重配六段旁白并按新时间轴混音；视频覆盖层改由真实播放状态统一推导，主题换源期间用 `is-switching` 强制隐藏黄色播放按钮，异常事件顺序不再遮挡视频；新增换源异常与文案门禁回归。
- Agent 刷写 Skill（2026-12-18）：删除移动端文案生成模块；新增 `.trae/skills/bikepower-flash/`（SKILL.md + `scripts/flash.py`），esptool 优先：读取固件索引、下载并核对 SHA256、自动扫描串口并识别 ESP32-C3（460800 失败降 115200）、从 0x0 全量写入、`verify_flash` 回读校验并硬复位；写入失败重新握手重试一次，串口占用/无串口/错芯片/握手失败/回滚未确认均有退出码与处理指引；页面提示词缩短为只指向公开 SKILL.md（非默认版本/板型才追加说明），按钮文案统一为“复制刷写提示词”，示例 Agent 按 WorkBuddy、Trae、Codex 系列排序；站点生成器把 Skill 发布到 `/skills/bikepower-flash/`；桌面刷写页与移动首页各保留一个复制按钮，离线手册同步；新增 22 项 Skill 脚本离线回归与复制按钮浏览器回归。
- Pages CSS 深度清理与视频响应优化（2026-12-18）：`pages-experience.css` 删除历史旧教学样式、无效选择器与重复覆盖声明，合并 80 组同选择器基础规则，859 行 / 76.1 KB 收敛为 674 行 / 62.0 KB（规则块 829→644，声明 2,771→2,283），清理前后计算样式与关键截图 0 差异；暗/亮演示视频从原始 1080p 重压为 1280×720 / CRF 25 / GOP 60 / AAC 80k 单声道，启用 faststart 并控制响度 -16.5 LUFS、真峰值 -1.0 dBFS，体积各降约 47% 至约 3.0 / 2.9 MB；视频首屏保持 `preload="none"`，新增悬停 / 触摸 / 键盘按需预热、加载与缓冲状态反馈、播放 Promise 错误处理、播放中换主题等待 seek 后恢复进度、章节跳转等待 seek 再播放；新增真实 Range 分段视频浏览器回归，浏览器入口增至 21 个，离线手机手册同步。
- Pages 细节续优化（2026-12-18）：刷写页进度条改为自定义空轨道与金色/绿色填充，避免未下载时默认样式误显示为满格；比对页折叠项、采集卡片与差异概览统一为圆角软表面，移除剩余硬底边线；浏览器回归与静态门禁同步覆盖。
- Pages 全宽柔和视觉与连接态修复（2026-12-18）：遥测条移出顶栏，改为顶栏下方独立圆角状态带，修复连接蓝牙后与导航、GitHub 和右侧工具重叠；桌面主面板去除 1320px 画框和左右边线，铺满视口，首页内容轴放宽至 1440px；亮暗主题引入低对比度透明分隔线、柔和描边与轻阴影，平台区、视频章节、功能卡片、刷写页、手册、实时监控、设备状态和移动引导统一改为圆角表面与间距层级，移除大面积 1px 实线网格。
- Pages 主题自适应演示视频（2026-12-18）：新增暖纸亮色版 `usage-demo-light.mp4` 与 `usage-demo-poster-light.jpg`，复用原配音与四章节时间点；桌面、移动端与离线手册按 `data-theme` 自动选择亮/暗视频与封面，播放中切换主题保留进度并继续播放，视频元信息条、边框与封面同步主题；保持 `preload="none"` 首屏不下载。
- Pages 文案复核（2026-12-18）：移除首页、移动引导、视频元信息、手册入口与分享 meta 的“67 秒 / 67 SEC”时长话术，统一“使用演示 / 观看演示”；修正桥接校正“固定偏移”、等待时保持 0 W 不回退模拟、支持两个下游连接等事实口径；刷写七步流程对齐页面实际按钮，首页与移动端统一 `04 FEATURES`、常见使用场景、排查蓝牙适配差异、电脑端工具等表述；离线手册与相关门禁同步。
- Pages 审美升级（2026-12-18）：首页改为暖纸色技术手册 + 墨黑 + 琥珀金的编辑式视觉，补大号 `BikePower C` 字标、品牌水印、硬件规格栏与金色左缘固件状态条；视频区统一深色元信息条与分段章节轨道；平台条改结构化矩阵，功能区改引言与 2×2 细线卡片；移动端改 60px 页头、2×2 平台网格、计数器章节标题、编号场景与深墨电脑端交接卡；离线手机手册同步，96 Node / 20 浏览器入口 / 17 站点生成等门禁全通过。
- Pages 首页视频演示与网页端复核（2026-12-18）：桌面首页改为居中主视觉并接入 67.5 秒使用演示视频（豆包 TTS 3.0 · 云舟 3.0，`preload="none"`、1280×720 封面、播放覆盖层与 4 个章节跳转）；移动端只读引导页与离线手机手册同步视频区并补 GitHub 页头入口；手册页头和第 3 章增加视频入口；更新 title/description/OG/Twitter 分享信息；本地预览服务增加 Range 支持，视频可拖动。
- Pages 细节复核（2026-12-18）：首页统一 1080px 内容轴并收紧间距；移除固件假进度线，强化平台条、能力标签与功能卡片在亮暗主题下的层级；视频初始只显示封面与播放按钮，播放后出现原生控制条；900–1100px 未连接首页恢复单行导航；移动导航按 5 列/2 列自适应并去除相关负字距。
- Pages 连接门：连接成功后解锁蓝牙工具并停留在当前页，未连接 BLE 深链先回首页、连接后再进入目标工具；打开时背景 `inert`、Tab 焦点锁定、关闭恢复焦点，飞入动画结束后倒计时卡片与“立即进入”恢复可点击。
- Pages 最简首页与渐进披露：默认停留最简首页，只保留固件刷写与功能介绍；未连接隐藏全部 BLE 导航、工具页和状态栏，连接后才显示，断开后回到首页；FAQ 页面及入口隐藏，故障排查保留在手册第 14 章；移动端仅保留功能介绍、四步操作说明与电脑端指引，移除刷写和蓝牙连接入口；设备按钮交互演示撤出，保留文字与状态图，并由首页 67.5 秒视频演示承接；导航补 GitHub 图标外链。
- 主题与骨架：桌面 ≥1240px 恢复 264px 左侧目录（含阅读进度），900px+ 增加 `--page-bg` 灰底与 1320px `border-x` 主面板；手册页隐藏 IDE 状态栏，未连接隐藏顶栏空指标；卡片圆角统一 9px，移除卡片投影与装饰渐变，长文段落启用 Source Serif 4。
- 金色预算与短屏：设备比对按步骤只保留一个 primary；1366×768 首次访问默认收起底部面板并修正监控网格高度；刷写页“下载并准备固件”移到升级说明前；设备状态页移除重复主题按钮并补空图表状态。
- 对比度与性能：亮色 `--faint`/`--accent`/`--amber` 与暗色 `--faint` 提升到 AA；MyWhoosh 标识 151 KB 压到 18 KB；`phone-portal-source.js` 改为打开手机演示时按需加载；补 OG/Twitter/canonical、`<noscript>`、skip link、每页唯一 h1 与粗指针 44px 目标；Pages 不再发布 `device-status-mobile.html` 内部原型。
- 验证：完整 20 浏览器入口、96 Node 测试、17 站点生成测试、BLE 监控静态门禁、离线手册同步、Badcase 0、Markdown 102 文档 0 错误、docs 质量门禁 80 PASS/2 WARN/0 FAIL；`operation_gate --level quick` 的 Pages/BLE 监控/门户/站点生成等 Web 相关项全部通过，本地整包另有两个非 Web 环境项失败（Python 3.9 asyncio 0.02 秒超时、macOS 缺 `openssl/sha.h`）。

## [4.5.3] - 2026-12-13

### 变更摘要
- 桥接扫描兼容性：广播 UUID 解析扩展到 16/32/128 位三种列表，CPS（0x1818）不再因放在 32 位或 128 位字段被漏掉；地址类型接受 0–3（含 public identity 与 random identity/RPA）并保留原始类型用于连接，不再直接丢弃。
- 候选表容量：同地址空间的基础地址与 identity 地址合并，public 与 random 不混用；满槽时 CPS 优先替换非 CPS，不替换已经展示的 CPS 候选。扫描结束仍无 CPS 声明时，才列出有名字且未经确认的设备供测试。
- 桥接测试与输出：按 0x2A63 特性分别启用通知或指示；支持读取但没有可用订阅的功率计持续轮询，有订阅但长时间未收到有效数据时才补采样。功率帧不含曲柄数据也可以通过测试，不虚构踏频。
- 配网页删除记录：删除最后一台功率计后自动切回模拟输出并提示保存；未选择设备时身份区不再因空对象抛错，删除按钮和保存按钮恢复可用。
- 固定功率保存：`encode` 与 `save` 补默认地址、空名称和明确失败提示，不再静默返回；`copy_identity` 与 `replace_slot` 只在真实桥接模式携带。
- 设备端保存：`copy_identity` 仅在真实桥接来源生效；`addr_type` 合法区间由 0–1 放宽到 0–3，与扫描侧一致。
- 验证：领域 6251/0、桥接扫描/会话/运行时和配网页保存通过；新增指示订阅、无踏频功率帧及持续读取用例。前一测试镜像连接 R200 24125 收到 2 帧有效 CPS，但未观察到非零功率；正式镜像真机验收另行记录。

## [4.5.2] - 2026-12-08

### 发版摘要
- 桥接扫描：候选表不再被无功率声明的分包覆盖，保留完整名称并上报容量截断；同名设备按最低 RSSI 让位。
- 桥接临时接入：发现阶段与订阅后首包分开计时，慢通知不再被 5 秒超时误判；会话资格与实时样本有效性解耦，断连清除资格。
- 配网页：保留失败阶段、错误码与有效/无效通知计数，扫描刷新不再吞掉失败提示；候选测试超时自动释放按钮。
- 验证：桥接主机回归、双主题三宽度门户、脚本单测 6/6、Badcase 与 ESP-IDF production 构建通过；实板 P0 见随附证据，双板桥接实测见 PROGRESS。

- 桥接扫描优先使用空槽，保留分包名称并显示候选截断；发现与订阅后首包分别计时，临时测试的两份合法通知不受实时样本过期重置影响。门户保留失败阶段与错误码；实时功率与踏频归零规则不变。
- 新增 Windows 双板免按键验收：隔离镜像自动开热点，结束回刷原候选；只重试状态读取，不重发写操作。脚本单测 6/6。BP_4F4A 前次扫描 5/5、临时测试 4/5；复测首轮 Windows WLAN 驱动断开，后续轮次未执行。NVS 有效配对密钥未变，通知订阅记录和射频校准有变化，严格验收未通过。

## [4.5.1] - 2026-12-03

### 发版摘要
- 桥接收敛：真实功率 ≤0 或断连时，功率与踏频同步归零，不保留旧踏频；补回 0 W 与断连同步归零的回归断言。
- BLE 绑定：修复全新 flash 或 NVS 整片覆盖后绑定 namespace 不存在，导致首次配对被永久判定为存储失败的问题。
- Pages：刷写页默认只展示最新版本，历史版本收在“展开历史版本”按钮内；展开后可选择旧版并保留回滚风险确认，移动端同步精简。
- 验证：Windows 实板 P0 5/5 PASS（串口启动、配置读写 E2E、骑行 BLE、20 次连接/断开重连、317.4 秒/20 轮耐久 735 条通知）；P1 十项仍 NOT_RUN。

## [4.5.0] - 2026-12-01

### 发版摘要
- 桥接稳定性：修复复位后桥接全 0W 的三处竞态（样本龄时间基、可选名称/DIS 读取阻塞、连接成功前断开过滤），真实功率计重连恢复到约 1.8 秒 READY；真实桥接与模拟来源共用同一输出路径。
- 功能收敛：删除独立速度计与轮径/浮动配置，保留跑步速度与 FTMS 兼容；桥接功率计设备信息默认折叠；配网页去掉重复的来源/链路/选中设备等信息。
- 配网与交互：配网态不再屏蔽调功按钮，短按减、长按加保留二次确认语义；编译日期固定为 `yyyy-MM-dd`，前端兼容旧乱码尾部。
- 稳定性：新增 WiFi/BLE 生命周期监督与异常恢复；按钮补充边沿队列、溢出重同步与健康检查；HTTP 正文总时限、DNS 套接字任务所有权与有界退出；修复单设备重连空等、失败会话原地提升等问题。
- 验收：领域/主机回归、配置 302、协议向量与 10 分钟耐久通过；BP_3AEE 实板完成桥接 5 轮/5 分钟、配置 E2E、模拟 FTMS 控制与重连测试（详见 `tests/reports/` 与 `build/release/4.5.0/test-report.md`）。

### 桥接复位全零三处定点修复与候选重测（2026-11-30）
- 修复连接/样本回调比主循环now稍新导致无符号差误超时，负样本龄归零并保留回绕/真过期；修复名称/DIS全范围UUID读取约30秒pending拖断功率，改GAP/DIS范围信息句柄直读，缺失/错误不阻断CPS。
- 修复成功回调前同上游central断开被尚无句柄过滤，按当前代次/角色/身份或空中地址接纳并清connecting；其他peer/旧代次仍隔离。生产host先RED再PASS；限频Host诊断仅DIAG编译块，不改SDK、安全权限、GATT缓存或生产增加Host轮询。
- 最新无DIAG应用1203104B、SHA256 `768487E22E58BA4B2EAA044D647A48CC0B79C76BE53AD76971EBC100C67048FE`仅写应用并独立verify/ROM启动PASS；3轮35秒/2次开发板复位各35CPS全非零/34同源踏频PASS，5分钟300CPS全非零/299同源踏频差分与新鲜遥测、free最低130372B、CPU峰值2.40%、通知失败增量0。NVS48→48有效记录全保持，交接短测31CPS全非零；前镜像0A55B652五轮/4次复位和5分钟PASS分开记录。
- 最终软件会话/领域6250/0、NVS3605、快照/配网按钮/队列/监督/DNS、FTMS标准/广播/多客户端/协议3项通过，本轮600.6秒76循环mock/hostPASS。完整quality_gate/当前镜像虚拟固件矩阵未执行；实板复位不是上游断电，BLE资源不是常驻WiFi成本。
- 正式严格门禁BLOCKED：P0 PASS3、全配置与模拟骑行/FTMS实板NOT_RUN2（Windows未配对），P1/上游物理断电/实体按键/热点未验。保留旧FAIL，不新编号/提交/推送/tag/Release，独立速度计删除/配网调功/页面日期与收敛保持，WiFi仍300秒闲置关闭。详情 `tests/reports/bridge-race-fix-20261130/test-report.md`。

### 修复候选烧录复测与发行门禁（2026-11-29）
- 修复候选SHA013BF5…已烧入BP_3AEE应用区，完整私有Flash备份、独立verify和ROM启动PASS；首次启动前NVS逐字节相同，测试后48项有效配置/身份/绑定记录保持。
- 5分钟真机连续真实桥接PASS：300CPS/280非零、295新鲜遥测、free最低130264B、CPU峰值8.55%、boot保持；下游双次独立连接断开PASS。
- 开发板复位恢复仍FAIL：第2轮30秒31CPS全0W，追加90秒91CPS全0W/无同源踏频；第3轮中止。最终另次复位后恢复30CPS/28非零不抹掉失败。
- Windows目标未配对，配置读写与模拟骑行/FTMS控制P0未执行。正式严格证据门禁BLOCKED，不选择新版本/提交/推送/tag/Release。相关软件/三宽浅深浏览器复跑及本轮10分钟600.6s/76循环mock/host耐久PASS。
- 候选留板，完整结果 `tests/reports/release-retest-20261129/test-report.md`；未清配对/驱动/系统BLE、未改WiFi常驻或用旧证据替代新验收。

### 速度计移除与配网按键/异常恢复（2026-11-29，本轮本地）
- 删除独立骑行速度、轮径、浮动的领域/配置/NVS/API/网页与派生入口，保留跑步速度和原FTMS兼容；CSC恢复曲柄5B/Feature0x02，移除错误轮速累计及桥接尾部发送。
- 保持schema15与显式快照布局，兼容schema14校验迁移及已生成schema15；旧JSON删除字段忽略，身份/主备列表保留。NVS3605断言与旧快照存取/重启回读PASS。
- 配网短长按继续既有调功，只有二次确认那次释放忽略；事件时间/press_id及独立按钮静态队列预留边沿、溢出重同步、空闲GPIO复核/健康deadline保护。
- HTTP正文总时限、DNS socket任务所有权/有界退出/旧任务重启拒绝；WiFi/BLE停用15秒生命周期监督，异常复位不强删协议栈任务，正常配网退出不重启。网络仍同步、全局TWDT PANIC未改，实体风险不宣称全部闭合。
- 软件核心/新故障回归、领域6250/0、NVS3605、协议3项、浅深三宽浏览器和静态门禁通过；10分钟600.6秒121循环PASS。最终候选构建1202416B、SHA256 `013BF5B7E48B0EFC3680F778095A390C642E8836B694E9935CDF0518FEFC74D6`，内联109565B保持预算。
- 本轮未再次烧录/实板验收/提交/推送/发布，WiFi300秒闲置关闭不变；原失败记录不覆盖，完整结果本地 `tests/reports/stability-fixes-20261129/test-report.md`。

### 候选稳定性审查（2026-11-29，只审查，未修生产缺陷）
- 用户实测反馈无问题单列；候选对正式v4.4.2核对完成，不能把已存在的优化冒充此次新增。
- 核心软件10分钟603.4秒/76循环PASS；生产控制/配置/桥接/广播/跑步/停止及浏览器核心回归多数PASS。原通知接口参数与CSC Feature测试期望漂移仍红。
- 当前候选真机约300秒通知/时间推进/boot保持正常，301CPS/279非零、292不同序号遥测；free窗口最低59968B、largest47104B，低于脚本80KiB门槛，整体FAIL。lifetime最低39956B不作本窗口新低；配网态不等同已测AP客户端或WiFi开关差分。
- 新复现待修：速度/轮径/浮动快照遗漏、旧schema14快照拒读、桥接隐藏速度应用差异、CSC轮速1Hz累计错误/桥接通知长度、过期确认触发WiFi。HTTP/NimBLE停止无界、慢读取无总deadline、按钮丢边沿/DNS生命周期与WDT只告警风险登记，未冒称已定位实板卡死唯一原因。
- 本轮只读/离线测试，没有修改WiFi常驻策略、生产缺陷、配对或再次烧录；审查在本地 `tests/reports/stability-review-20261129/review.md`，不发布。

### 桥接候选烧录与实板回归（2026-11-29）
- 候选应用区烧入 BP_3AEE，写入与独立摘要核验PASS，首次启动前NVS逐字节不变；测试后用户配置/身份/绑定记录保持，内部GATT缓存/PHY单列。候选SHA256 `C342BBB1B2C7D8C7F63B9FC5252FCA0FEBEA8630E218544A125CB1AFC3BEA611`。
- 启动、双次下游连接断开、两轮遥测/CPU/RSSI/退订PASS；首轮25CPS/22非零与同源踏频通过。两次复位恢复回归Windows GATT Unreachable、后续90秒全0W，自动恢复不稳定仍OPEN。
- 上游独立8CPS短测通过，交接前20秒21CPS/19非零与踏频恢复，最后成功不覆盖失败；配置未写、测试连接已释放。热点页/上游物理断电/5分钟耐久未验，未提交/推送/发布，候选留板供用户复测。

### 单设备重连连续等待与页面信息核对（2026-11-29，本轮本地修改）
- 仅一台已保存上游时，自动定向连接连续等待广播 60 秒，失败/窗口到期后 250 ms 重试；多设备维持 8 秒候选连接和 3 秒轮转间隔，临时测试不延长。手动暂停仍停止自动恢复，不改变 NVS 设备清单或配对密钥。
- 修复同地址失败会话被当作可原地提升的连接；ERROR/STALE 请求必须重建会话，避免立即重试无效果。两份合法样本及 0W 等待门槛不变。
- 功率计 DIS 默认折叠，手动展开不再被校正编辑强制收起；未提供字段不生成占位，配置回读不覆盖已读 DIS。清理设备列表两处“首选”，保留名称/地址/单处状态；正常 LIVE 隐藏重试与倒计时，异常恢复显示。
- “App 订阅”改为“广播服务”，按已应用配置显示，不再将写死服务清单冒充客户端订阅；本机固件与可覆盖 DIS 固件版本区分，删除身份网格重复设备名称。
- 编译元数据由 CMake 固定为 `%Y-%m-%d`，去掉 Windows 时区编码；前端兼容旧带时间/乱码尾部字符串，非法日期/未知值显示破折号，不转换时区。
- 新增回归先复现单设备 3 秒空等及乱码显示失败；生产回调 ASan/UBSan、领域 6250/0、主备测试与协议向量通过。宿主替身日志修复 unused TAG；浏览器日期边界拦截初次因回调第二参数被当 Request 失败，已修正，不降低判据。编译与最终浏览器结果见本轮 PROGRESS 记录。

### 配网页信息收敛（2026-11-29）
- 桥接模式：功率计 DIS 设备信息默认折叠；“复制设备信息到开发板”仅在该功率计可复制时出现。
- 删除重复信息：“配置来源”（恒为真实功率计）、信号链路图（“下游已订阅”为写死状态；上游功率计名称与状态改在“运行详情”展示）、与“实际来源”重复的来源摘要、与状态标签重复的等待摘要和提示条、校正标题的校正值（只留公式行）、与设备列表重复的“选中设备”行和写死的“功率 / 真实踏频”标签。
- 桥接模式下顶栏体重 / FTP / 阈值心率只影响模拟心率，心率关闭时隐藏。
- 百分比校正公式行改为“输入 × 300%”形式（整数百分比）。
- `check_portal_structure` 新增“脚本引用的元素必须在页面存在”检查，动态创建的元素按基名识别。

### 桥接服务发现改为列出全部服务并原地重试（2026-11-29）
- 修复桥接重连慢：连上功率计后按 UUID 查找 CPS 服务会偶发回“找不到”（对端属性表其实完整），固件据此断开重连并等待，实测每次复位要失败 2–9 次、10–30 秒才恢复输出。改为列出全部主服务后挑选 CPS，发现步骤缺目标时在同一条连接上每 200 ms 重试、最多 4 次（`BLE_BRIDGE_DISCOVERY_RETRIES` / `BLE_BRIDGE_DISCOVERY_RETRY_MS`）。实测 BP_3AEE 复位后约 0.3 秒内连上模拟功率计 BP_4F4A，三次复位均无发现失败。
- 桥接会话失败时输出 WARN 级串口诊断（失败阶段、错误码、重试次数、距发起耗时），连接结果与订阅成功为 INFO 级（默认日志等级下不输出）。
- 新增规则 `BLE-3d`；宿主会话测试补“原地重试后成功”与“重试用尽才失败”两个用例。

### 校正整数化与桥接重连提速（2026-11-29，未提交）
- 配网门户功率校正输入改为整数：瓦数与百分比统一 `step=1`、数字键盘不再显示小数点，旧的 0.1% 精度配置读回时四舍五入为整数百分比（`bridge_percent_x10` 存储格式不变，兼容旧配置）。
- 桥接重连提速：定向直连改用 30 ms 持续扫描窗口（`BLE_BRIDGE_CONN_SCAN_*`，连接间隔仍用 NimBLE 默认值），重启后的功率计广播更快被发现；断电无样本判定由 10 秒缩短到 5 秒（`BLE_BRIDGE_NO_SAMPLE_MS`）；等待阶段定向轮转间隔由 5 秒缩短到 3 秒（`BRIDGE_BACKGROUND_INTERVAL_MS`）。不启用后台扫描，符合 BLE-2。

### 桥接等待状态不再显示为模拟（2026-11-29，未提交）
- 真实桥接来源下，接收信号为 0 W 或骑行台断电无信号时继续以 0 W / 0 rpm 输出，不回落到固定模拟功率；百分比校正对 0 W 输入仍保持 0 W。
- `bridge_runtime` 状态名改为 `waiting_for_meter` / `waiting_probe`，`actual_source` 改为 `bridge_waiting`，不再把桥接等待阶段报告为 `simulation` / `fallback_simulation`；门户与 mock 同步，补百分比 0 W 与断电无信号回归。

### 桥接搜索期间改为 0W 等待（2026-11-28，未提交）
- 问题：冷启动或功率计停脚时，桥接快速恢复失败后进入完整模拟降级，下游收到固定模拟功率；后台每 60 秒只定向探测一台，表现为断电重开后“回到固定模拟功率”。
- 修改：`bridge_failover` 新增 `has_live_source` 判定，仅 `LIVE` 且样本有效才视为真实来源；后台定向轮转间隔由 60 秒缩短到 5 秒。`app_main` 在真实桥接来源下始终走桥接输出路径，非 `LIVE` 时强制 0W / 0rpm；手动停止同样保持 0W，切回模拟来源才恢复固定模拟输出。
- 门户将“模拟降级”改为“等待功率计 · 0W”，降级摘要改为等待说明；mock 与浏览器/handler 测试同步改为零值期望。规则 `BLE-3b`/`BLE-3c`、README 与用户手册同步。未发布、未烧录，真机功率计场景待用户确认。

### Pages 通用文案入口（2026-11-15，本地）
- 分享入口改为“生成文案”，面板改为“文案生成”；删除当前正文和复制/分享反馈中的闲鱼售卖及交易措辞，保留功能、平台、操作和真实使用提示。TXT改名为BikePower文案参考.txt，离线预览同步更新。配图形式待选择，尚未制作/接入，不影响已有文字复制分享。未提交、推送或部署。
- 通用文案验证：模板7/7与完整Node96/96、最终分享29浏览器专项、打包17/17、脚本语法/离线同步/diff与当前dialog/TXT无售卖平台措辞检查PASS。仅网页mock，图片未制作，真实手机分享未验。

### Pages 客户文案精简（2026-11-15，本地）
- 分享标题改为“BikePower 蓝牙运动助手”，按功能特点、支持平台、怎么使用组织；去掉芯片、已刷固件/DIY、协议、采样和遥测术语，电脑分析改为查看数据/检查连接/保存报告。成色配件选填，空值不生成占位；版本只供核对，不写入客户文案。复制、分享、确认与固定使用提示保持，离线预览和TXT同步更新。未提交、推送或部署。
- 本轮验证：模板7/7、完整Node96/96及刷写DOM/遥测入口PASS，分享29浏览器专项、打包17/17、离线同步、页面结构与脚本语法、diff检查PASS，双主题截图人工查看。未重跑完整20浏览器入口，真实手机与闲鱼发布未验。

### Pages 分享完整恢复与分析判定修复（2026-11-15，本地）
- 恢复右上角闲鱼分享入口与全部依赖，旧文案结构改为功能/平台/操作/交付/须知；新增按键调功及电脑分析、商品资料折叠、标题/正文/整段独立复制、固定须知附加、非法与未知版本提示。未采用刷等级、全平台兼容、精准/最稳、固定不退换、旧操作阈值、虚构成色/价格/库存等话术。
- 修复健康检查FAIL步骤仍overall ok，区分流程完成与判定；getAvailability未取得记WARN，报告保留实际窗口帧数/Hz/间隔而非无线丢包率，异常消息转义与中途断连失败保持。比对不再无条件描述单下游容量，固件/BLE/NVS/SDK保持不变。
- 当前96Node（模板7项/健康5项）、29分享专项、完整20浏览器入口串行全PASS，17打包、300常量与离线同步/BLE Monitor静态PASS；手机演示0像素差异，最终空文案门禁29分享专项再次全PASS。证据登记 docs/archive/31-pages-listing-share.md。普通Badcase PASS不解除新增资源未跟踪限制。
- 仅本地恢复，未提交/推送/部署/设备刷写。实体手机键盘、原生分享与闲鱼发布未测，模板不保证类目准入或商品认证。


### 发布范围收敛与 Badcase 门禁（2026-11-15）
- 发布决定：`v4.4.2` 正式包只含 `generic-c3`，`m5stamp-c3` 不出包；GitHub Release 正文与 `build/release/4.4.2/release-notes.md` 已同步范围说明。
- 删除 `v4.4.2-rc1`：Release（7 个资产）与远端 tag `68d8883`、本地 tag 均清理；其镜像 SHA256 `2DEE4E282093EB7971688218940E46B850EAF9B29109393E3F0DBD5F6330C1F7` 保留在本记录备查。
- 新增 `scripts/tools/badcase_gate.py`：BC-01 HTML 引用未提交/不存在资源、BC-02 文档链接指向未跟踪文件、BC-03 `Test-Path … -and` 参数陷阱、BC-04 `core.bare` 误置；`tests/test_badcase_gate.py` 7 例正反样例；接入 `quality_gate.py`（docs job）与 `pre_push_gate.py`。
- 新增 `docs/dev/73-badcase-gates.md`：逐条记录事故、代价与规则；BC-05..08 为无法自动判定的提交纪律（白名单 add、动共享工作区文件先备份、干净索引跑门禁、偶发失败只重跑不改代码）。
- 连接引导收尾：`tools/web/ble-connection-help.js` 剩余 `BikePower` 旧名统一为 `BP_xxxx`，`tests/test_ble_connection_help.cjs` 23/23 PASS。

### Pages 连接失败引导补 Windows 实测解法（2026-11-14）
- 背景：用旧板刷 v4.4.2 后 Windows 连接蓝牙失败，在“设置 → 蓝牙和设备 → 设备”删除该设备后重连即恢复（本机实测）。
- `tools/web/ble-connection-help.js`：新增 `staleBond`（“系统或 App 里残留了旧设备”）分类，覆盖“能连上但读不到数据 / 立刻断开 / Unreachable”；`disconnected` 与 `generic` 补上“删除这台 `BP_xxxx` 后回 Pages 重新连接”的步骤；`pairingSteps` 设备名统一为 4 位命名。
- `tools/web/ble-monitor.html`：手册「蓝牙连接异常分类与解决步骤」顶部新增“刷机后连不上的已知解法”，FAQ Q07 与 8 处设备名文案由 `BikePower` 改为 `BP_xxxx`。
- `docs/user/02-user-manual.md`：新增“Windows 刷机后连不上的已知解法”与故障表行；`docs/dev/66-pages-connection-recovery.md` 增补第 16 类与判定边界（管理员清缓存、重启蓝牙服务不写进用户指引）。
- 验证：`tests/check_ble_monitor.py` 全 PASS。

### 测试脚本与工具链修整（2026-11-14）
- `tests/ble_selftest.py`：`scan_device_and_adv` 改用 `BleakScanner.find_device_by_filter`，显式地址只做精确地址匹配、不名称回退、不触发全量 discover，广播声明服务集合同回调取得；`tests/test_ble_e2e_transport.py` 由报错恢复为 10/10 PASS。
- `tests/ble_config_e2e.py`：恢复阶段失败时增加一次硬复位 + 有界重连后重试（最多两轮），降低“设备停在测试覆盖名 `BP_E2E`”的残留概率；仍失败时错误信息提示改用 `--address` 或 `erase_flash` 重烧。离线回归 `tests/test_ble_config_e2e.py` PASS。
- `scripts/flash_latest.ps1`：修正第 70 行 `if (Test-Path $p -and -not $x)` 的参数解析错误（`-and` 被当作 `Test-Path` 参数），改为括号分组；`Parser::ParseFile` 语法解析通过。

### Pages 手机售卖文案分享（本地）
- 新增右上角分享入口与可编辑实体设备文案面板：真实商品资料、已装固件、实际功能、本件实测平台，详细/精简模板即时生成，手动编辑不被资料变化覆盖。
- Clipboard写入/传统复制/长按选择降级与系统分享增强；导出前核对，取消不自动外发、不自动发布，不读取设备配置。保留模拟与真实测量、适配参考与实测、非官方认证、平台内交易及售后责任边界；不保证类目准入。
- 离线手机手册同步，打包包含新增资源；模板5项、当前89Node、29浏览器专项、17打包、300常量检查通过。20浏览器入口分批均取得PASS，初轮蓝牙15/16分类FAIL及并行修复复验留痕；实体手机/真实分享/闲鱼发布未执行，见 `docs/archive/31-pages-listing-share.md`。
- 本执行未提交/推送/部署，未改固件/BLE/WiFi/NVS/SDK；共享工作区其他操作的136f7c0已夹带部分分享入口，但JS/CSS/生成器仍未完整提交，不宣称线上完整可用。被并行生成覆盖的离线逻辑已恢复并复验。


### v4.4.2 正式发布（2026-11-14）
- 发布形态：GitHub **正式 Release** `v4.4.2`（非 draft、非 pre-release），tag `v4.4.2` 指向 `9ada47c`，资产 4 个：`generic-c3-v4.4.2.bin` 1,267,456 B（SHA256 `6858F6F8874B93DCD2967336B9BA42C5979C52B70211B5EFB2FFCF51631D7996`）、`.bin.sha256`、`bikepower-c-v4.4.2.zip` 1,489,104 B、`.zip.sha256`。
- 构建门禁：`release_build.py` 正式入口（带 `--evidence` / `--endurance`）全 PASS——merge、evidence-validate、endurance、docs、manifest、zip，总耗时 104.5s。
- 真机 P0 5/5 PASS：`serial_boot`、`ble_config_rw`、`ble_cycling`、`ble_reconnect`、`soak_5min`；P1 十项与物理按钮/LED、配网热点实物仍 NOT_RUN，未计入通过。
- 证据口径（如实记录）：P0 五项在 v4.4.2 源码线的预发布镜像（SHA256 `2DEE4E28…6330C1F7`）上采集；正式镜像为同一源码线重新编译（非 bit-exact 复现，差异来自构建期元数据），已对正式镜像重跑配置 E2E / GATT 重建 / 重连 / 广播命名（`BP_4D5A`、`BP_3AEE`）并全部通过，日志 `tests/logs/cfg-e2e-mac-formal.log`。
- 正式镜像烧写复核：mac `/dev/cu.usbmodem2101` 与 Windows `COM205` 均 `erase_flash` + 写 0x0 + `Hash of data verified`，复位后广播名 `BP_xxxx` 生效（`10:20:BA:CC:3A:EE` 广播 `BP_3AEE`，rssi −38 ~ −50）。
- Windows 中央复验受阻（未完成项，如实记录）：清除缓存设备（提权 `pnputil /remove-device`，8 个 `BTHLEDEVICE` 节点归零）并重启 `BTAGService`/`bthserv` 后，连接仍成功但首个 GATT 读即 `Could not read characteristic handle 45: Unreachable`。**A/B 对照**：同一块板刷回预发布镜像（`2DEE4E28…`）表现完全相同，证明与正式构建无关，属本机蓝牙栈对该设备的链路状态问题；因此 `ble_cycling` 的 ERG 复跑未在正式镜像上重新取得，HW 侧改用 mac 侧正式镜像的配置 E2E 与 GATT 重建作为回归证据。
- 发布副作用：tag push 触发 Pages「Deploy BLE Monitor and Web Flasher」由 release 触发（run 43605432415）。

### v4.4.2 预发布（2026-11-14）
- 发布形态：GitHub **pre-release** `v4.4.2-rc1`，tag 指向 `2eeddf8`，资产含 merged bin、`.sha256`、整包 ZIP、`manifest.txt`、`test-report.md`、`user-manual.md`。
- 镜像：`generic-c3-v4.4.2.bin` 1,267,472 B，SHA256 `2DEE4E282093EB7971688218940E46B850EAF9B29109393E3F0DBD5F6330C1F7`；已用 esptool 写入 `COM205` 0x0，烧写校验通过，复位后广播 `BP_3AEE`（rssi −41）。
- 门禁状态如实记录：P0 PASS 3（`serial_boot`/`soak_5min`/`ble_reconnect`）、FAIL 1（`ble_config_rw`）、NOT_RUN 1（`ble_cycling`）；P1 十项 NOT_RUN。正式版仍需等这两项闭合。
- `ble_config_rw` 根因定位：八组读写与错误路径全 PASS，失败只在重连阶段。实测断开后 60 秒内未见广播、串口复位 2.1 秒即恢复；`test-report` 与台账据此记为 FAIL（Windows WinRT 断开后未释放链路 → 设备保持连接态停止广播），属既有 P2「Windows 断开后链路占用边界」，非固件缺陷。
- 测试脚本增强：`tests/ble_config_e2e.py` 的重连与复位后连接改为 `connect_with_retry`（6 次 × 4 s 有界重试），不放宽任何通过判据；复位后重连实测仍失败，说明该边界未消失。
- 烧录 merged bin 后 `stage3_conn_test.py` 复跑：第 1 轮连接/断开正常，第 2 轮 3 秒扫描窗口内未发现设备（等待约 15–20 秒后设备恢复广播），与上述根因一致。
- 配对路径打通（`ble_cycling` 由 NOT_RUN 转 PASS）：固件为 `NO_INPUT_OUTPUT + SC + bonding + mitm=0`（Just Works），用 bleak `client.pair()` 可直接完成系统配对，无需人工输入；配对后 FTMS-CP `RequestControl/StartResume/SetTargetPower 200W` 全部返回成功，ERG 收敛 200W，Stop/Pause 正常。Windows「添加设备」列表不显示该设备属 LE-only + 系统缓存行为，不是广播缺陷（广播 flags=0x06、可连接、含 1818/1826/180d）。
- 骑行自测判据修正：`tests/ble_selftest.py` 改为以**广播声明的服务集合**校核 GATT 一致性，并按当前掩码语义决定是否要求 CSC——掩码含「踏频随功率」时固件按兼容模式不注册 0x1816（踏频由 CPS 曲柄字段承载），此前脚本硬性要求五服务导致误判 FAIL；同时保留「广播声明但 GATT 缺失」即判失败的漂移检查。
- `ble_config_rw` 在配对完成后仍 FAIL：断开后设备持续不广播（6 次有界重试全灭，直至硬复位才恢复），确认该边界为 Windows 中央独占链路，非固件缺陷；本机 WinRT 无法闭合，需换干净中央（macOS/Linux 主机或 Android 端）复验。
- `ble_config_rw` 已在 macOS 干净中央复验 **PASS**：按发布资产重刷（SHA256 `2DEE4E28…6330C1F7`，esptool `Hash verified`）后跑 `tests/ble_config_e2e.py`，固件标识、八组全量读写、stale revision 拒绝、CANCEL 不落盘、不完整事务拒绝、非法值不污染、revision 改写、重连读取、重启后 NVS、GATT 重建、掩码触发断连重广播、恢复与恢复后持久化全部通过，**5 次重连均首次尝试成功**；自此 v4.4.2 真机 P0 达到 **5/5 PASS**（P1 十项仍 NOT_RUN，物理按钮/LED 未验证）。

### WiFi 热点名规则 BPW_XXXX（2026-11-14）
- 配网热点从 `BikePower-XXXXXX`（AP MAC 后 3 字节）改为 `BPW_` + BT MAC 低 2 字节的 4 位大写 hex，与 BLE 名后缀同源：同一块板 `BP_3AEE` 对应热点 `BPW_3AEE`，用户可一眼对应设备。
- 实现：`main/bikepower_config.h` 新增 `WIFI_SSID_PREFIX "BPW_"` 与 `WIFI_SSID_FORMAT`；`main/radio_ctrl.c` 的 `build_softap_ssid()` 改用 `esp_read_mac(mac, ESP_MAC_BT)` 取样并套用 `WIFI_SSID_FORMAT`。
- 同步更新用户文档、README、Pages 演示文案、`tests/README.md` 与 `tests/check_config_consistency.py` 断言（原断言固定要求 `BikePower` 前缀与 `"%s-%02X%02X%02X"` 格式）。
- 配网页占位同步：`main/web/index.html` 的设备名占位从 `BikePower-C3` 改为 `BP_XXXX`（改为 placeholder，避免静态值被误当实际设备名保存）；`tools/web/phone-portal-source.js` 与 `docs/user/pages-mobile-guide.html` 由 `build_phone_demo.py` / `sync_user_docs.py` 重新生成，设计演示页同步更新。
- 边界：SSID 只在长按 + 二次确认进入配网模式后出现，需人工按键触发，本轮未取得热点实物证据。
- 最终镜像复核：1,201,936B，SHA256 `65B6CD5039D2E4DB7CDCA76DE7513B86A1231816807FBCA77E8ABAF61481F225`，内含 `BIKEPOWER_GIT_SHA=8067dae`；Flash `0x10000` 回读与构建产物全等，镜像内可见 `BPW_` 前缀字符串。同一镜像上 `soak_5min` 321 秒 10 轮、CPS 通知 155、失败 0 PASS，`ble_reconnect` 两轮独立扫描/连接/断开 PASS。
- 含配网页占位的最终镜像：1,201,936B，SHA256 `46A1387F8ED5010965053CD07643A04A2A0A8E3EBD170714876B3E3354B94928`，`BIKEPOWER_GIT_SHA=a41e4e7`；Flash `0x10000` 回读全等。该镜像 `soak_5min` 310 秒 9 轮、CPS 通知 136、失败 0 PASS，`ble_reconnect` 两轮独立扫描/连接/断开 PASS；台账按此镜像与提交重录。

### 当前镜像 5 分钟耐久与断开重连取证（2026-11-14）
- `soak_5min` PASS：Windows 端 10 轮各 15 秒连接，扫描失败 0、连接失败 0、累计 CPS 通知 153，日志 `tests/logs/soak-8c09507-win.log`。
- `ble_reconnect` PASS：两轮独立扫描/连接/显式断开全部成功，两轮命中同一地址 `10:20:BA:CC:26:22`，日志 `tests/logs/stage3-8c09507-win.log`；串口状态机日志因 `CONFIG_LOG_DEFAULT_LEVEL_WARN=y` 未输出，未作为判据。
- 前置失败归因：设备处于手机连接态时停止广播，扫描必然失败（`tests/logs/soak-21e2d83-mac.log` 10/10），叠加旧脚本 `BikePower` 精确匹配；脚本已统一为 `BP_` 前缀匹配。
- 未闭合：`ble_cycling` 写 FTMS 控制点返回 `Insufficient Authentication`（Windows 未与该板配对）；`ble_config_rw` 末段持久化后重连仍 `Unreachable`。
- 复核重烧（2026-11-14 晚）：以仓库 HEAD `732350a` 重新 reconfigure 构建并烧录 `COM205`，镜像 1,201,952B、SHA256 `75EF47B1F19657332292205DD819AFDC3ACE7D7ACBB40566E8CA6B0FAAEB74C9`（内含 `BIKEPOWER_GIT_SHA=732350a`）；Flash `0x10000` 回读与构建产物 SHA256 全等，确认烧写内容与源码一致。
- 换成另一块板 `10:20:BA:CC:3A:EE` 复测：广播名按规则派生为 `BP_3AEE`（第二条板级证据），`soak_5min` 303 秒 9 轮、扫描/连接失败 0、累计 CPS 通知 138 通过；`ble_reconnect` 两轮独立扫描/连接/断开通过，两次均命中 `10:20:BA:CC:3A:EE`。

### NVS 清理后 GATT 恢复与配置 E2E 复测（2026-11-14）
- 现象：Windows 侧对已配对过的设备出现 `Could not get GATT services: Unreachable`，此前一度只枚举到 1800/1801/180A 三个服务；mac 侧同地址也读不到服务，设备广播正常。
- 处置：仅擦除 NVS 分区（`esptool erase_region 0x9000 0x6000`，保留 app 与镜像身份），清除设备端配对与 GATT 缓存记录后重新枚举。
- 结果：同一镜像重连稳定返回 8 个服务（1800/1801/1818/180d/1826/180a/7a5a0000 配置/7a5a1000 遥测），证明固件 GATT 数据库完整，"缺服务"是两端中央缓存而非固件缺陷（`tests/logs/cfg-e2e-21e2d83-nvs-clear.log`）。
- 配置 E2E 复测：八组全量读取 schema=14、stale revision 拒绝、CANCEL 不落盘、不完整事务拒绝、非法值不污染、八组改写后 revision 2、重连读回、恢复后读取全部 PASS。
- 未闭合：脚本末段"持久化后重新连接"仍复现 `Unreachable`（两次独立会话一致），ble_config_rw 仍记 FAIL；设备重启相关实现未进一步改动，避免在未确认根因前变更固件行为。

### BLE 设备名规则 BP_XXXX（2026-11-14）
- 出厂默认 BLE 名改为 `BP_` + eFuse BT MAC 低 2 字节的 4 位大写 hex：本机板 BT 地址 `10:20:BA:CC:26:22` → `BP_2622`（另一块 `…3A:EE` → `BP_3AEE`）。7 字符可完整进入主广播包，不再受 `BLE_ADV_NAME_MAX_LEN=11` 截断。
- 优先级：显式 `devname`（配置服务/门户写入）> MAC 派生 > 常量兜底；派生只在名称为出厂默认或空名时发生，且只改内存不写 NVS，避免旧默认名残留在已烧录板。
- 唯一性取舍：4 hex 共 65536 空间，试产批次（≤100 块）重名概率 <8% 可接受；超过 100 块建议改 6 位 `BP_XXXXXX` 或由生产工装直接写 `devname`。
- 测试脚本改为前缀匹配：`tests/ble_adv_scan_readonly.py`、`tests/ble_broadcast_monitor.py`、`tests/ble_config_e2e.py`（E2E 改名目标 `BP_E2E`/`BP_E2F`，默认 `--device-name BP_`）。
- 其余设备脚本默认名同步为 `BP_` 前缀并按前缀匹配：`ble_selftest.py`、`stage3_conn_test.py`、`ble_telemetry_e2e.py`、`core_device_e2e.py`、`device_profile_ble_harness.py`、`device_soak_5min.py`（原默认 `BikePower` 精确匹配在新命名下必然扫描失败）。
- 实物验证：镜像已烧录，空中扫描得到 `BP_2622`，DIS 读取型号 `ESP32-C3`、固件 `generic-c3-v4.4.2`、序列号 `BP-1020BACC2620`。
- 取证边界：`sdkconfig.flash.tmp` 为 `CONFIG_LOG_DEFAULT_LEVEL_WARN=y`，INFO 级启动日志不输出，串口取证以 ROM banner 加 BLE 名称/DIS 为准。

### GATT 缓存配置对齐与中央缓存排查（2026-11-14）
- `sdkconfig.defaults` 显式开启 `CONFIG_BT_NIMBLE_GATT_CACHING=y`。干净 defaults 生成配置时 IDF 5.5.4 该项默认关闭，与 v4.4.1 已发布镜像不一致；开启后镜像增加约 16KB，GAP/GATT(0x1800/0x1801) 与 2A05/2B29/2B3A 随数据库注册。新配置已构建、烧录并通过串口启动检查。
- 固件侧权威证据：串口诊断确认本地 ATT 库存在 0x1800 handle=1、0x1801 handle=6、2A05 def=7/val=8（`tests/logs/diag-gatt.log`）。
- 复核边界：macOS CoreBluetooth 对该外设返回的是缓存视图，服务列表与特征值均不随重刷更新（同一镜像回读 `build/readback.bin` 与 `build/bikepower-c.bin` SHA256 全等，设备仍报旧 GitSha），因此"缺 1800/1801"不能直接当作固件缺陷；清理系统缓存需管理员/重启，列为人工待办。
- `tests/test_maintenance_tools.py` 增加符号链接权限探测，Windows 非开发者模式仅跳过 alias 子用例，避免 WinError 1314 令文档门禁整体失败。
- 构建身份：GitSha 在 CMake 配置期注入，改动提交后必须 reconfigure 再 build，否则镜像仍带旧 SHA；本轮已以 `BIKEPOWER_GIT_SHA=3fecd5e` 重建并烧录。

### v4.4.2 通用 ESP32-C3 候选准备（2026-11-13）
- 本轮版本与修复版本升级到4.4.2，稳定基线仍4.0.0、schema14、ESP-IDF5.5.4；正式Release/tag尚未创建，不覆盖v4.4.1。
- 纳入下方已整合的设备配网页固定IP入口、中文断线恢复、有限GET重试、首载恢复、草稿保留与写结果待核实；同期Pages手动下载/真实进度属于网页独立变更。
- 同时继承v4.4.1之后main已整合的受限JSON导入、构建期压缩和NimBLE adapter边界加固，不把新SDK或扩大资源配置混入本候选。
- 本轮严格软件143PASS/2工作区WARN/0FAIL、领域6250断言、82Node、19浏览器入口、生产配置构建和10分钟mock/host耐久（601.2秒47循环）通过；虚拟26PASS/1SC未取得。原配置与4MiB Flash私有备份完成，实体和提交后镜像验证继续；历史PASS不替代当前镜像。候选须经用户手动验证与明确发布确认后才创建正式发行。

### Pages 手动下载与真实进度（2026-11-13）
- 替代本日自动预下载：页面打开、索引重载、版本切换仅读取版本资料，不下载manifest/bin；用户点击“下载并准备固件”才下载。下载完成后复用内存内容，另存电脑入口独立标明。
- 原生进度条显示真实收到字节/总大小/百分比，清单与SHA256校验为不确定状态；100%下载不代表刷写完成。卡片与向导同步，取消保留终态、手动重试、切版取消旧请求且不自动续下。
- 生产刷写使用ready-only门禁，未下载/校验失败/缓存失效不选串口、不隐式下载；下载与刷写分开，保留显式回滚、安装确认、跨标签页互斥及真实刷写状态。实体板未刷写，固件/vendor/SDK/NVS不变。
- 验证：45项刷写会话/缓存回归（本轮新增4项）、82Node单元、19个浏览器入口、17打包及结构/30操作覆盖全部通过；真实组件专项验证零自动下载、字节进度同步、取消重试、ready-only门禁和原串口终态，双主题与窄窗保持。离线手册仅同步新增样式；未测真实网络提速，不宣称下载速度变快。

### 设备配网页固定入口与断线恢复（2026-11-13）
- Captive探测303统一到固定设备IP，已知系统检测域名下先跳转再初始化API，不反射Host/query，不改DNS/BLE/设备资源配置。
- 请求失败提供中文连接恢复卡、重新连接和设备地址入口；首载失败可原页恢复，旧实时数值隐藏，状态待确认。仅只读恢复按2/4/8秒三次退避后暂停，断线不续期、不自动保存；草稿保留，丢失写确认始终待核实，明确用户动作才可再提交。
- 原HTML/CSS/JS及110KiB总预算保持（111748字节）；实际重定向函数ASan/UBSan、三检测域名/双主题/四宽/失确认/首载恢复专项和全部19浏览器入口通过，手机演示0像素差异。严格软件143PASS/2工作区WARN/0FAIL、领域6250断言、IDF5.5.4双板构建通过；当前候选虚拟协议26PASS/1SC未取得，旧失败保留。固件版本仍4.4.1，不刷实体、不发Release；vivo热点、切网/锁屏真机仍待验。

### Pages 固件预下载与真实刷写引导（2026-11-13）
- 支持 Web Serial 的桌面浏览器读取版本后异步预下载当前固件；只保留一份有界内存缓存（10分钟），版本/路径/大小/SHA256共同标识，切换版本取消旧请求，同版本并发去重。手机只读页不预下载，失败不循环重试；用户点击刷写时重试或加入现有下载。
- 预下载校验大小与SHA256，刷写前复制并再校验；安装清单使用独立副本，缓存不被Blob路径修改。不会自动选串口、打开设备或写入；保留显式安装/擦除/回滚确认与跨标签页互斥。
- 刷写向导跟随会话和安装组件可见DOM：选择、准备、确认、连接芯片、擦除、写入百分比、收尾、释放和失败；100%不冒充成功。重开/回退不覆盖活动状态，关闭/取消/失败保留原因，不统一退回选择串口。修正全量0x0固件不勾Erase仍覆盖配置和绑定的旧说明。
- 验证：41项刷写会话（新增5项缓存回归）、安装DOM状态专项、78项Node单元、18个浏览器入口、17项站点打包及页面结构/30项操作覆盖通过。完整浏览器回归在干净主线加本次六文件修改的隔离副本执行，避免其他未提交门户修改干扰；最终版本/标题微调另复验刷写专项。未修改生产固件、NVS、SDK、版本或上游vendor，不刷实体板、不发固件Release。

### Pages 首页支持平台说明（2026-11-13）
- 手机首页头部简介下方与桌面首页加入 Zwift、MyWhoosh、顽鹿、骑鬥官方 Logo 与官网入口；小屏两列、600px 起四列，保留双主题、原比例与原色，资源同源打包。
- 简洁标明功能以平台/设备模式为准，以及骑鬥同屏心率需独立心率带；不表示官方认证或合作。Logo 来源与权属记录在 `tools/web/platform-logos/SOURCES.md`，名单来自维护者，不新增兼容性认证结论。
- 24 组线上/离线、双主题、320–1280px 平台专项通过；17 项打包、73 项 Node 单元、18 个浏览器入口及 BLE Monitor/30 项操作覆盖门禁通过。离线手册同步并校验通过，未修改固件/BLE/NVS/版本，不烧录或发 Release。

### 三链路测试计时修正（未发布）
- `virtual_observation`以固件uptime定义观察窗，宿主deadline约束读时钟/发送/等待；停钟、回退、重启、挂起、取消及缺帧12项回归，帧数仍需至少80%，不将超时或少帧放行。
- 实际三链路正式入口候选60秒设备窗口两路59/59帧，75秒上游恢复/原配置重启回读9PASS。信号前置/有界回收及bin/ELF/SDK/期望Git身份写入报告，`multi`入口接入双平台CI。
- 仅改测试/编排及相关文档，不改生产固件、SDK/栈/版本，不刷设备；历史FAIL保留，最终clean提交证据见交付记录。

### 自动工程改进（2026-11-12，未发布）
- 纯C配置导入先验证受限完整JSON对象，拒绝非法token/溢出/重复键/嵌套误匹配与缩窄溢出；失败保持原配置，旧schema迁移和业务夹紧保持。原6250领域断言、独立sanitizer/截断/固定seed回归通过。
- 构建期固定rJSmin1.2.5纯Python函数，完整Apache2许可证与来源保留；源快照/生成依赖接线，内联106831字节，17浏览器入口通过，不增加设备库或扩大预算。
- 新NimBLE adapter集中私有头、锁内在途检查与CCCD标志静态核验；不取消系统SC竞争保护。新增只读test doctor、SIGTERM前置/有界收尾、实际镜像SDK身份与私有虚拟panic取证入口。
- 当前双板构建与5.5.6独立候选/实际协议回归通过；1024/1536/2048栈虚拟panic取得CRC/ELF/符号化。SC指示未取得、实物保持待验，生产仍IDF5.5.4/coredump1024，未发新固件。证据与剩余优先级见[实施记录](docs/dev/70-automated-engineering-followups.md)。

### main 卫生与工程评审（2026-11-12）
- 内联生成器拒绝 `.h` 以外输出及源文件/符号链接/硬链接别名覆盖；Git 工作区审计正确消费重命名源路径，仍只读。两项先有失败负例，再修复与接入完整软件门禁。
- 矫正安全文档的加密/真实性/coredump边界、架构图和factory分区大小、历史虚拟板环境/发行状态；补齐索引和v4.4.1正式发行说明，未改运行态、schema、BLE或eFuse。
- 严格软件136 PASS/2工作区WARN/0FAIL、领域6250断言；Pages73单元/17浏览器入口及独立IDF5.5.4 generic构建通过。新特性、SDK升级和实物验收仅列待办，见[评审报告](docs/dev/69-main-hygiene-and-upgrade-review.md)。

### Pages 逐版本升级说明
- 7个当前可刷写正式版本分别展示新增、修复、改进、升级注意与已知限制；版本切换即时替换摘要，按钮前直接可读。无单列修复不编造，无新版本摘要不套用旧版。
- Release完整原文不再受900字符摘要限制；版本化来源catalog进入同源latest及历史索引，旧版单索引回退保持。同期Pages变更独立折叠，明确不随固件回滚。
- 增加版本来源/打包与双主题窄窗浏览器专项，保留回滚确认与串口互斥；无固件、MAC或NVS范围改动。结果见[升级说明验证](docs/dev/68-pages-firmware-release-notes.md)。

### Pages 刷写稳定性
- 选串口后显示清单/下载字节/校验/组件/打开串口状态，准备阶段可取消，超时迟到操作不创建安装且资源未释放不允许重试。
- 锁定ESP Web Tools 10.4.0完整同源按需模块，不改上游刷写内核；页面在DOMContentLoaded初始化，活动窄窗不隐藏安装弹窗，刷新后提示上次会话中断且绝不自动续写。
- 73单元、16浏览器入口最终通过，保留SHA256、显式确认、100%非成功与清理门禁；实体串口/烧录未验，详见[刷写稳定性](docs/dev/67-pages-flash-stability.md)。

### Pages 连接异常指引
- 蓝牙失败按选择/权限/环境/绑定/超时/断连/服务/通知/授权能力等15类提示，通用连接失败明确“原因未确定”，不统一归因其他App占用。连接门与监控直接展示恢复步骤、转义原始错误及单一分类入口。
- 全量刷写后明确NVS配置和绑定会覆盖；仅在刚刷机且曾配对或明确密钥错误时，提供Mac“忽略此设备”和Windows“删除设备”步骤。保持MAC/固件/用户配置及原握手互斥与取消保护。
- 新增分类单元与双主题桌面边界浏览器回归，接入既有npm门禁；补Python Playwright自己的Chromium安装，修复CI仅安装Node版本浏览器导致Python E2E无法启动的问题。结果见[异常恢复说明](docs/dev/66-pages-connection-recovery.md)。

### v4.4.1 已发布内容摘要（2026-11-11，仅 generic-c3）
> 本节位于历史合并记录下，但所列出厂默认与移动缩放内容已随 [正式 Release v4.4.1](https://github.com/MengEn-Ink/bikepower-c/releases/tag/v4.4.1) 发布。Pages 后续更新独立于固件版本；当前未验事项见 PROGRESS 顶部。
- 出厂默认加固：`power_bridge_config_defaults()` 显式设 `BRIDGE_SOURCE_SIMULATED`（不再依赖 memset 零值枚举），无用户心率配置时心率按功率经 FTP 区间平滑推导；host 单测补"出厂默认模拟来源且 device_count=0"断言。Host 6247/0。
- 心率连不上根因钉死（板端排除）：独立 bleak 探针未配对直连，CPS 22 帧、HRS 21 帧（176–178bpm 随功率变化）订阅成功；板端 ATT 订阅日志实证骑鬥在同一 BLE 连接上只订阅 FTMS-Bike/Status/CP，HRS 2A37 订阅 0 次、无第二连接、无加密变更。换全新 MAC（D0:20:BA:CC:3A:EF）后骑鬥仍不订阅 HRS，排除缓存假设。判定为骑鬥单 MAC 单角色绑定——同一地址被 FTMS 骑行台占用后不再发起心率角色订阅，UI 却标"已连接"致 0 bpm。板端 HRS 对多服务码表/APP 正常。
- 回退诊断广播实验（主广播加 180D、去短名）为生产行为：HRS 只放 scan response，主广播恢复短名；静态门禁 `adv_uuids[3]` 硬编码放宽为 `[\d+]`，广播字段 11 项 PASS、配置一致性 299/0。
- 配网页缩放修复：输入/选择/文本域 16px 防 iOS 聚焦放大、`text-size-adjust:100%`、`touch-action:manipulation`、子项 `min-width:0` 防横向裁切、toast 安全区；viewport 保留用户主动缩放。
- 生产镜像：sdkconfig.defaults 重新生成（NimBLE 3 连接/48 CCCD），`CONFIG_BIKEPOWER_DIAGNOSTIC_LOGS` not set，generic-c3 合并单文件 bin v4.4.1 已生成；板端烧录后探针 PASS（mask=15、CPS 16/HRS 16 帧、配置不变）。
- 已知限制：骑鬥内心率不同屏显示为客户端限制，需外接独立心率带（独立 MAC）；功率/踏频经 FTMS 正常。系统配对 Failed=19 为独立历史阻塞，不影响未加密 HRS notify。

### 已并入远程的 BLE/portal 改进
- BLE：修复布局已落盘但 Service Changed 未确认时再次启动，系统指示范围归零的问题；成功同步后按持久待确认订阅恢复完整范围，没有待确认记录不触发更新。补实际 IDF 编码、多 peer、满容量与读取故障回归，设备与虚拟板校验系统特征/范围；无线发送与确认仍为 NOT_RUN，见[恢复验证](docs/dev/65-service-changed-reboot-recovery.md)。
- 配网页：具体首错误可展开隐藏区域并聚焦，保留运动与模式草稿；新增恢复最新已应用配置，清除身份复制和临时选择，取消失败保留草稿。统一校验与字段赋值，原资源预算保持；恢复专项接入三条门禁。修复基线 CI 的本地报告链接与折叠来源测试入口，当前待办与历史阶段分离。验证见[草稿恢复报告](docs/dev/64-portal-draft-recovery-validation.md)。
- 配网页核心配置：初次默认固定模拟功率、踏频与随动心率，来源/机器人、心率模式、广播兼容及详情按需展开；已有配置恢复、不自动重置或提交，折叠保留草稿。顶部三项个人参数固定，五项数值统一为目标与右侧 `±浮动` 同栏和全宽滑杆；机器人六档滑杆联动 W/kg、整数功率及 FTP 范围。太阳/月亮主题图标、具体输入错误、保存忙态/失败保留、扫描焦点及无效配速修复同步。输入/强度/主题专项、双主题四宽与保存/桥接/跑步回归通过，手机演示与生产页 0 像素差异；最终内联 111,588 字节，原预算保持。构建、烧录与真机 `NOT_RUN`，按用户授权本地分批提交，见[设计与验证](docs/dev/62-portal-progressive-configuration.md)。
- 配网页：优化桌面独立输出摘要、手机首屏、字号、广播兼容行与保存状态；增加深浅主题及浏览器持久化，首次跟随系统，存储禁用仍可切换。主题不写设备配置、不续期；生产页、手机演示与离线手册同步。修正 CSS 内联压缩器的状态类名及后代伪类空格处理，双主题布局、对比度、保存/桥接/跑步浏览器回归通过，内联 96,925 字节，比原版增加 2,397 字节；本轮未烧录。
- BLE：控制者退订、断连、响应失败和复位通过释放代次触发主任务 ERG 清理；mailbox 隔离旧票据和旧代次。已绑定下游连接主动恢复加密，保留安全存储和访问权限。领域校验将仅兼容位广播掩码回退默认值。
- 测试：跑步四阶段按单脚步频和 Reset 后控制权/默认速度验收；HTTP/BLE harness 固定精确设备、revision 与异步事务并恢复配置；耐久逐路解析、检查末三帧功率与最低堆；遥测 E2E 有界等待 host 链路缓存就绪，正式 MTU 与通知判据保持严格。
- 工程：开发构建/清理共享锁，持续日志遵守 deadline；POSIX 环境及 Context 贯穿；缓存校验源指纹、配置、Git 与实际镜像。发行先核对权威证据，候选隔离，manifest/ZIP 复用权威检查器。
- 主机编译：测试 Makefile 统一启用 POSIX 2008 函数声明并传递 CPPFLAGS，修复 Ubuntu 新版 GCC 在 C11 模式下对 strnlen 隐式声明报错；严格声明编译、领域与协议向量通过，远端 CI 复测结果见本轮报告。
- 网页：关闭终态保护迟到回包；枚举失败按代次断连并释放监听；健康检查修复 window 遮蔽、DIS 统计和监听释放。文档链接门禁去重，截图归入 tests/reports。
- 验证：提交前完整 strict 130 项通过、0 失败，2 项未提交工作区警告；新增遥测缓存三项回归通过。Pages 47 项单元及 11 个浏览器入口、M5/generic 46/44 秒真实构建通过。通用板候选骑行、跑步四阶段、配置重启、控制点退订和遥测双次重连复测通过；macOS 首轮服务枚举异常经主机蓝牙刷新恢复，原失败保留。60 秒五轮耐久的第三轮五路只有 59 帧，帧数门禁未通过；最终提交的完整门禁、62 秒窗口复测、配置恢复、Git/镜像身份及 CI 结果由本轮报告单独登记。M5 RMT 修复保留独立待验证工作区，不包含在本轮主分支范围。

## [4.4.0] - 2026-11-09（仅 generic-c3 正式发布）

- 发布内容见下方 v4.4.0 条目；tag `v4.4.0` 与 GitHub Release 已创建，v4.3.3 保留。
- 实体验收：COM205 配置端到端 13 项全 PASS、三轮重连广播恢复、CPS 1Hz 通知 10 秒 10 帧正常；真实踩踏与 5 分钟实体耐久仍为 OPEN，见 [PROGRESS.md](PROGRESS.md) 待办跟进。

### v4.4.0（仅 generic-c3）
- 修复布局变更后重建等待死锁：配置提交要求重建GATT时，若对端（Windows）保留ACL不主动断开，广播会长期停摆。主循环改为先给 `RADIO_BLE_REBUILD_GRACE_MS=1500` 宽限，超时由 `ble_bikepower_stop()` 主动终止下游链路再重建；实测配置端到端由卡死转为13项全PASS，三轮连接/断开均正常恢复广播。
- 合并双下游+一上游CPS三链路、逐连接订阅/FIFO/代次与控制/配置所有者隔离；真实桥接不提供FTMS，schema14、配置与绑定保持。
- 修复stop锁超时原运行态损坏及Host stop失败清理锁存；生产stop故障注入回归通过。
- ZIP逐条目size/SHA256/CRC/重复项与内部manifest映射门禁；同大小篡改、重复条目、空manifest、CRC四负例及原样例通过。
- 正式兼容性连接前置夹具修正并补断连拒绝：23 Node及独立browser通过；耐久循环恢复原配置并在末尾独立关闭配网，两轮回归通过。
- 新IDF5.5.4生产候选app1165856字节构建通过；十分钟600.6秒/47循环和3次周期host通过；完整55专项首轮53/2，常量同步后299/0、门户原断言三宽复跑通过，原失败保留。Pages47单元/11入口browser、独立闲置三宽、docs79/2WARN/0FAIL通过。
- 实际NimBLE三链路9PASS，原安全/跑步PASS/OPEN1，SC仍NOT_OBTAINED。COM205仅刷候选应用并verify digest matched、ROM启动通过；刷前和刷后均WinRT枚举异常，当前版本BLE/P0无法取得，不清配对放行。NVS双读/CRC及受保护配置/身份/原密钥保持。
- 已分批提交推送5bbb374/deca711/5b11f0f，最终CI四作业success；clean项目候选构建/三链路9PASS/原协议PASS OPEN1，正式P0未取得不tag/Release。COM205回退此前确认正常三链路app并verify/启动通过，NVS回退差异仅PHY校准。合并镜像从0x0会覆盖NVS，应用保持式候选仅写0x10000；详见[收尾报告](docs/dev/52-release-440-closeout.md)。

### 发版前复核（只验证，待修）
- 用户确认桥接当前正常；未虚构设备矩阵或实测时长。生产代码/原测试与上次交付保持，未刷机/升版/提交/发布。
- 独立IDF构建、Pages47项单元/11入口浏览器、实际NimBLE三链路9项及原安全/跑步通过（SC仍NOT_OBTAINED）；完整专项门户路径补齐通过，两个旧兼容性夹具原入口仍失败，内存补前置后定位通过，不宣称full/strict全绿。
- 生产stop锁超时回滚、ZIP包内固件内容门禁、耐久重复fresh默认/closing前置失败已确定性复现并记录，未擅自修改。10分钟耐久未完成。见[发版前复核](docs/dev/51-pre-release-project-review.md)。

### BLE三链路候选（已实现，实体完整验收待补）
- 支持两下游客户端+单上游CPS，连接/订阅/响应按客户端隔离，同一快照分发；模拟FTMS单控制者，真实桥接不提供FTMS。
- 配置单写事务绑定发起连接，其他客户端不得写入或取消；服务表改变保存前检查并冻结新连接，失败解除冻结。容量3/活动6/绑定4/持久CCCD48，schema14及踏频随功率策略保持。
- 主循环重建后重新检查Host就绪，Host reset清ready，修复真实NimBLE虚拟回归捕获的已释放身份上下文访问；首轮FAIL保留。
- 通知和indication发送串行至Host队列，真实每连接在途检查避免系统SC竞争，同步busy不误标失败；固定IDF5.5.4私有头耦合需在升级时复核，不修改共享IDF。
- 最终Windows构建app1165744字节，SHA256 `070cf289b758ecc013bbbdb5758411a814d8998c923024e68d75861121538e7a`；相关13入口离线通过，领域6246/0、常量299/0，双遥测及系统指示竞争增强host通过。最终实际NimBLE三链路9项PASS（各53帧、上游掉线恢复、配置恢复/reset）；原安全/跑步PASS但SC indication为NOT_OBTAINED。
- COM205仅刷最终应用区并独立verify digest matched；启动20秒无致命异常，CPS/内存遥测各60帧，单下游最低堆151948字节，八组/身份保持且第一连接仍广播。原及最终NVS双读/CRC通过，配置/身份/原密钥保持，仅CPS/遥测CCCD更新；文档79/2WARN/0FAIL。见[实施报告](docs/dev/50-ble-multi-client.md)。实体完整三链路/WiFi峰值/目标终端/长时耐久未验，不作为正式发行；无本轮commit/push/tag/Release。

### 配网页闲置续期与结束页（2026-11-08，仅本地）
- 复用300秒deadline和renew接口；可信用户操作自动续期，连续活动合并，后台轮询/动画/程序滚动/空闲鼠标/切回页面不续期。最后30秒固定提醒，未保存修改不自动提交、不阻止闲置结束。
- 到期冻结续期并保留5秒提示窗口；配置接收期间过期拒绝提交。统一结束页区分已确认结束与网络不可达待确认，停止后台周期任务并禁用编辑，不冒充物理WiFi已关闭。
- 生产portal+cJSON ASan/UBSan、三宽Chrome闲置/旧响应/键盘触摸/后台恢复/断网重查、原异常/桥接与HTTP回归通过，常量299/0、文档79通过/2WARN/0FAIL。演示及离线手册由生成器同步。
- Windows IDF5.5.4 generic最终构建app1161456字节、页面94460字节，SHA256 `64d9998bfae174d5ebabfd04da8066bbfdb7daafa0eb0fe3f16ad67b09dcd6ec`；原WARN/分区、schema14和前轮默认15保持。已提交 `b1a2337` 并推送，已烧录 COM205（哈希校验通过、启动无panic、只读扫描 CPS/HRS/FTMS 无 CSC）；实物手机热点、WiFi退出/BLE共存及长时耐久仍待验收。报告 `tests/reports/portal-idle-20261108/result.md`。

### 踏频随功率默认开启（2026-11-08）
- 新增 `BROADCAST_MASK_DEFAULT=15`，配置/引擎/BLE初始化和空掩码回退使用同一常量。保留数据位ALL=7、schema14及历史已保存掩码，不强制开启旧设备兼容位；用户可关闭恢复独立CSC。
- mock默认15、保存范围支持兼容位，拒绝只剩兼容位；增加默认值、旧schema保留、JSON缺省/显式7、生产服务/快照和HTTP7/15往返回归。手册、技术参考与生成演示来源同步。
- 最终领域6246/0，桥接/主备/遥测、生产服务/快照ASan/UBSan、标准协议、HTTP事务和常量299/0通过，文档门禁79通过/2工作区警告/0失败。原RED四项、JSON夹具缺bridge_devices、测试宏名错误及文档fixture漂移失败保留，修正测试输入/宏后原断言通过。
- ESP-IDF5.5.4独立generic构建通过：app1153312字节、SHA256 `5b5c2301f5c3890e426f0053f96a2246e91ec037e6b6e213a4c2a2669c28ff60`。本地修改，未刷真机、提交、发布或升级版本，不将旧码表验收转移到新构建；报告 `tests/reports/cadence-default-20261108/result.md`。

### BINAVI 功率优先配置验收（2026-11-08，无源码变更）
- 最新 USB 日志目标 `cbsc→cad`，功率页在踏频建链后才打开；CPS UUID 原已排第一。用户选择不再提供独立踏频连接，使用现有“踏频随功率”。
- 手机配网页保存 mask `07→0f`；重启后八组回读仅 Core[14] 一字节差异，CPS/HRS/FTMS 保留、CSC 从 GATT/广播关闭，不改变其他配置或默认值。
- 电脑同一 CPS 连接 20 秒/20 帧：245–263 W、曲柄解码 84.05–93.02 rpm；采样前后配置一致，释放连接后复位恢复功率广播。用户反馈“可以了，功率正常了”；码表踏频连续显示和长时耐久未单独确认。
- Windows Control CCCD ATT0x1B 与 GATT Unreachable 原失败保留，独立回读确认原配置未变，不清配对放行。未刷固件、改代码、提交或创建发行；本地证据 `tests/reports/binavi-power-discovery-20261108/result.md`。

### COM205 单边绑定修复与页面实连验收（2026-11-08）
- 根因：板端 NVS 只读解析显示 `nimble_bond` 仅有 `local_irk_1`、无 `peer_sec_`/`our_sec_`，而电脑侧 `is_paired=true`，构成单边绑定；电脑用旧密钥发起加密恢复，板端回 0x06（PIN/Key Missing），Windows 随即 HCI Disconnect。
- 修复（仅该设备）：`_bt_unpair.ps1` 定向解除电脑侧记录 → 系统 `PairAsync` Default/None 两次 Failed → 改用仓库 `_bt_pair_custom.py`（ConfirmOnly + ProtectionLevel NONE）配对成功 `status=0 protection=1`。
- 证据：配对 HCI 摘要 handle 3585、`Encryption Change status=0 enabled=1`、事件零丢失；配对后（硬复位后）回读 NVS，`nimble_bond` 由 2 条增至 12 条，含 `our_sec_1`(88B)、`peer_sec_1`(88B)、`rpa_rec_1`、`csfc_sec_1`、`cccd_sec_1`。
- 验收：复位后免配对复连（WinRT/bleak）9 服务、DIS 序列号 `BP-1020BACC3AEC`、CPS 连续通知；公网 `#/monitor` 实连 BikePower，17:04:23 建链、枚举 7 服务、订阅 CPS/HR/CSC/FTMS，实时功率 282→244→245 W、样本 30→71、通知间隔 0.6 s，DIS 可选信息缺失如实提示。
- 新边界（未修）：GATT 客户端断开后 Windows 仍保持链路，板端不广播、选择器看不到设备；复位板子后恢复。是否加页面/手册提示待定。
- 边界：未刷固件、未写配置、未改系统蓝牙设置、未清除其他绑定；原始 NVS/ETW 留私有诊断不外发。报告改动见 PROGRESS.md（`tests/reports/` 被忽略，不入库）。

### Pages 断连误判与握手隔离（2026-11-08）
- 修复 GATT 断开后 DIS/服务发现失败被空数组掩盖、误报设备缺少运动服务；各异步阶段核对实际连接与本次取消状态，可选DIS缺失不冒充完整读取成功。
- 同设备在途握手共享、已连接对象复用；超时/取消保留底层在途互斥至收尾，迟到返回不能继续读取或发布成功，暂停/刷机交接隔离旧任务。失败/断连释放监听器，已知页面主动断开记录原因。
- 验证：修复前生产页面替身故障RED；完整11个浏览器入口、47项Node单元、15项站点生成、13组配置异常恢复、静态契约/手册一致性通过。Windows夹具LF正则首跑失败后兼容CRLF复跑通过，不放宽业务断言。
- 真机边界：原生Chrome本地候选连续CPS/CSC约9分钟、539样本，核对为COM198同名板，已释放，不算用户COM205验收；COM205无复位串口采集空日志，定向10秒扫描未见其广播，未据此归因。用户独立Chrome/COM205/无其他连接的立即断开实际发起方仍未知，不改固件/配对/配置。
- 源码与回归 `907579a` 已push，正常pre-push六项通过；远端CI和Pages待本次最终结果核验。

### Pages 蓝牙连接反馈与刷机弹窗（2026-11-08）
- 真实 Chrome 复现「目标端实测」暂停标记跨刷新保留，连接按钮被拦截却仅向折叠日志输出；监控页新增可见暂停说明与「结束实测，恢复网页连接」入口，保留跨标签防占用与手动重连规则。
- 蓝牙选择中、取消、权限拒绝、连接失败与无已授权设备均直接反馈，选择器防重复点击，requestDevice 保留真实点击用户激活。
- ESP Web Tools 10.4.0 增加独立中文 DOM 适配器，覆盖刷写确认、擦除风险、进行中、错误与完成；仅可见成功终态后自动关闭，串口释放成功才显示完成引导。关闭、失败、写入100%与收尾中不视为成功。
- 验证：新增双主题浏览器专项通过，覆盖模拟CPS选择/服务/订阅/260W通知/断开及真实组件渲染的成功关闭与蓝牙衔接；实际初始化失败与取消原回归通过。单元47项、站点生成15项通过。首轮新夹具重置暂停标记造成FAIL已修正，旧失败保留；完整整站10个浏览器入口全PASS；手机原严格触屏与像素比较0差异通过。
- 用户批准提交与Pages部署：源码与回归 `f491262` 已推送main，正常pre-push六项门禁通过。远端CI与Pages以本次最新提交结果为准，固件v4.3.3不变，不创建Release。
- 本机原生Chrome实际打开蓝牙选择器并发现BikePower，随后取消；未新增绑定、写入配置、刷写硬件或修改固件。


### 离线 full 门禁第二轮闭合 + 真实浏览器回归（2026-11-08，独立QC）
- Host 领域 6237/0；BLE E2E 传输在 Windows IDF Python 3.11.15 下 8/8 OK（证 py3.9 asyncio 无事件环为纯环境）；门户 JS、监控页内联 JS、web-flash node 单元 46/46（含跨标签 Web Lock）在 Windows node v22.23.2 下 PASS。
- 会话安全 ASan、门户 runtime/faults 从独立冻结快照 `release-snapshot-4ecf069-020141`（排除 build/.git/node_modules）确定性重跑 rc=0 PASS，非"瞬态"推断；快照内 ble_bikepower.c sha256 `db7afdbe…` 与跑前不同，证实源被并发改写。
- 真实浏览器 E2E 全绿：锁版本 chromium v1248 (CfT 156.0.8078.4) 本机下载被网络阻断，**未用旧 chromium-1194 冒充**；按授权改用系统已装 Google Chrome 156.0.8078.80，经单写预加载 `tests/_syschrome_preload.cjs`（node）与隔离 venv `build/test-venv`（python playwright 1.64.1，`PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1`，`SYSTEM_CHROME` 指同一 Chrome），9 个 node 浏览器用例 + 2 个 python 门户用例（bridge/exception，320/390/1440 三宽）全 PASS，断言零改动。
- 核心流程耐久 mock 真实 600.4 秒 / 48 cycle PASS（非 15 cycle 替代），为 mock HTTP+host 算法，不代表真机无线/按键耐久。
- 硬A侧（执行方上报，非本QC独立验证）：新生产 CCFD 完整 E2E 恢复 + 独立 restart PASS；SC 直连诊断子项已 PASS（state 0→14、两次 NimBLE 头、14 EDONE + gap 960 = ACK，已 QC），不等于生产最终门禁；设备五轮控制（5×60）正在修当前 UUID/旧 test 期待，尚未闭合。#14 生产最终门禁、#16 干净构建精确 flash 读回、CI、新鬥骑人工结果仍待，不旧 PASS 迁移。

### 本地虚拟开发板工具链
- 新增Windows原生构建+WSL2仿真与Apple Silicon/Linux入口，固定ESP Emulator0.51.0、Bumble0.0.219、esptool4.11.0和运行依赖；Mac未实机验证。
- 实际C3固件NimBLE、八组配置事务/重启/GATT重建/恢复、SC checked LTK/ERG/绑定复连/跑步回归通过；dirty候选和4ecf069已提交基线分别验证，不转移PASS。UART精确写读仅4 KiB，GDB断点/栈/单步已验证。
- 九项辅助安全单测通过；修改后异常和取消保持FAIL/非零，恢复原八组并reset回读通过。新增独立虚拟CI和公开报告筛选，提交级远端结果待核验；不操作真机、不提交旧生产修复、不放行发行。

### 启动保护回调最小修复验收（#13完成，仍不发行）
- 新生产安全/订阅缓存ASan/UBSan专项通过；新增实际IDF存储初始化覆盖与生产on_sync重安装顺序回归，覆盖缓存/广播前安装、失败锁存及NVS异常拒绝启动。
- 补齐进程IDF_PYTHON_ENV_PATH构建通过，生产e84a3dcf…e006eb7保持，app1153296字节。仅日志隔离镜像两次实物启动确认同步前包装读写删除不在位、同步后四回调全在位且failed=0；诊断已撤回，无诊断生产候选已刷入并esptool verify_flash摘要匹配，本轮全字节应用读取未完成。
- 原八组/DIS/序列号复位后独立最终回读一致，NVS刷前两次独立读取及刷后24576字节逐字节相同、10条受保护有效blob CRC通过；本轮未删配对/密钥、不写用户配置。stub完整/分块短包与单包停滞失败保留，已停止恢复设备运行；ROM NVS/分区只读备份不冒称全Flash。
- 已绑定跨服务表、Service Changed订阅持久化/发送/确认、五轮控制耐久和完整新最终镜像门禁仍未完成。电脑is_paired=false、板有测试密钥，当前保持密钥条件下未擅自初始化；新鬥骑复测恢复待验，main仍4ecf069，无本轮提交或发布。

### 最小订阅缓存候选（未提交，仍未通过正式门禁）
- 保留密钥、用户配置与按配置裁剪服务，仅用注册布局SHA256区分跨表旧CCCD；保留已有Service Changed订阅并置变更标志，相同布局/Host重复同步不重复清理，删除/落盘/回读失败阻止广播。
- 通用C3候选app1153152字节、SHA caf973be…0bf2472构建0error、应用区精确刷读，原配置保持；真实Git副本生产缓存、原安全和标准专项通过。完整新聚合未执行，host替身不代替无线。
- 正常pair后的完整配置E2E：读取/错误拒绝/修改/普通复连/重启持久化通过，服务表重建后WinRT灾难性故障、自动恢复Unreachable，轮内未清配对；新候选耐久未执行。不能将旧镜像五轮PASS转移。
- 失败现场有效NVS读取：布局32字节CRC有效、安全记录2条、CCCD为0；不证明重建前订阅状态或全部异常唯一根因。完整Flash读取因传输损坏失败，部分原件保留不当有效备份。
- 保留绑定复位和定向发现仍不能恢复，仅为收尾清本轮电脑pair；随后原八组恢复提交/回读/重启回读与独立DIS/串号核验通过，手机及板密钥不清。WARN启动20秒无致命标志。
- 新修复未提交、无v4.3.3 tag/Release。Service Changed订阅与客户端缓存刷新链路仍待核对；未擅自启用引入动态服务行为的标准Database Hash/Robust Caching。

### v4.3.3 正式发行被真机门禁阻断
- 修复与文档已分批提交推送，生产修复a274bfe、最终构建源4ecf069；对应CI完整通过，包括锁定依赖浏览器回归。尚无v4.3.3 tag或Release。
- 最终4ecf069镜像1151584字节、应用SHA5a6bb6bc…138c961精确刷写回读。原BLE自测通过（四路各17通知，320W实测321W，Stop回179W）；五轮耐久在完成第一轮60秒后第二轮GATT Unreachable失败，自动恢复报WinRT灾难性故障。旧候选41209d的五轮PASS不能代替最终镜像。
- 普通复位和定向发现恢复失败，缓存发现返回Meta长度19而非12；仅为恢复现场清本轮电脑测试配对后独立原八组/DIS/序列号读取一致、重启保持。该清理不记正式重连PASS，板端测试绑定仍保留，未降低FTMS认证。
- 记录级核对：当前服务表与若干持久CCCD句柄不匹配，含通知标志映射到只读DIS字段；支持跨服务表订阅缓存失配线索，但尚未证明它是全部WinRT失败唯一根因。服务表版本/订阅恢复策略需继续修复并重新验证。
- 最终P0：serial_boot与ble_cycling PASS，ble_config_rw NOT_RUN、ble_reconnect与soak_5min FAIL；正式发行禁止放行，完整证据见本轮本地报告。

### 计划发行范围
- 通用 ESP32-C3 单板发行，保留稳定基线4.0.0；M5Stamp C3没有本轮实物证据，不提供未经验证的对应固件。
- 修复Windows首次加密成功但复连缺密钥问题，启用标准持久绑定、存储校验和Service Changed；保留FTMS加密，不使用逐轮删除配对的测试捷径。
- 原配置schema/分区、public本机身份、WARN日志、禁止开机自动WiFi保持。首次训练控制由系统配对；最多四个客户端，不自动淘汰或覆盖旧绑定。单侧忘记设备后需要定向维护，当前无用户清绑定入口。
- 当前候选用户已确认继续发布，最终构建、五项P0、附件严格校验和远端发行结果写入随附测试报告。鬥骑新候选按用户要求跳过，物理按钮/LED/热点/跑步App和多客户端满容量及真机存储故障注入未执行，不记通过。

### 持久绑定修复与验证
- Windows无配置写入配对复连抓取确认：首次加密status0/enabled1，第二次LE建链成功后恢复加密status0x06/enabled0，Windows主动断开；StartEncryption参数被采集提供程序裁剪，不推断密钥、EDIV或Rand。
- 用户授权持久绑定：标准NimBLE绑定NVS容量4、ENC/ID分发与SC Just Works；本机public广播不变，FTMS两Profile加密要求保留，不擦除用户配置、不自动删除旧绑定。
- 增加项目侧启动记录格式与恢复校验、同身份记录更新实际落盘回读、存储写/删失败保护；容量满拒绝新增，旧会话永远ENOENT模型撤换。
- 新生产函数ASan/UBSan及实际IDF容量/重复配对前置专项通过；第一持久绑定候选44145c…构建/应用区回读及三次SC加密恢复通过，已绑定GATT重建后WinRT全量发现失败保留，不作为通过。
- 增加host同步时全范围Service Changed通知。最新4.3.3/e3c0551 dirty生产候选app1151584字节、SHA41209d77…582de7c已刷并精确回读；未配对八组完整配置E2E通过。测试peer仅定向清理，用户namespace与本机IRK保持；一次复制时间戳导致增量复用私有清理镜像被hash核查发现，强制重编译并回刷正确生产，错误原件保留。
- 最新生产候选正常配对后五轮各60秒、四路通知总计300.031秒、五轮Request/Start/非法-1W拒绝/320W/Stop响应正确，末功率318–324W、空闲堆最小153116字节、发送/分配失败0；不在轮间删绑定，原八组恢复和重启读通过，独立读再次一致。首次测试脚本漏配对ATT0x05被拒、原配置恢复后补正常pair复跑，未降低认证。
- 新源码离线full43PASS/0FAIL、Host6237/0、10分钟mock48轮600.0秒通过；首次full环境遗漏5FAIL保留，修正解释器PATH与实际cJSON路径后原断言通过。浏览器使用playwright1.52，锁定1.64.1验收待最终提交CI；最新候选已绑定跨服务变化完整配置E2E、重启持久化和原配置独立回读通过，WARN ROM启动无致命标志。用户收到该候选结果后确认继续发版；最终已提交镜像P0/tag/Release/Pages仍在执行。

### v4.3.3 正式发版准备（历史准备轮）
- 本轮目标为通用 ESP32-C3 正式版；版本元信息更新为4.3.3，稳定基线4.0.0保持。只发布具备本轮完整P0证据的板型；鬥骑按用户要求跳过新版本复测，旧手机验收不代替本轮门禁。
- Windows目标广播正常但GATT Unreachable，现场is_paired=true。用户授权仅清本设备Windows旧配对后，is_paired=false，完整八组/DIS/15字节序列号快照立即读取成功；未修改手机或板上配置。此为受控恢复证据，重复加密建链仍待本轮验证，不能把清除旧配对当作固件重连修复。
- 最新完整4MiB Flash私有备份已校验保存。4.3.3/e3c0551 dirty候选独立构建完成，125个bt编译单元无绑定定义、WARN日志和禁止自动WiFi已核验；首轮ROM调试符号路径警告补齐本机已安装目录后消除，原日志保留。
- 发布前受控实物复核仍使用留板4.3.2/669127d候选：不配对的两次独立扫描/连接/断开通过；临时模拟全广播模式首次SC控制Request/Start/320W/Stop通过，末值323W；断开前原八组恢复提交已确认，随后第二次新连接GATT Unreachable失败。清理测试新建Windows配对后独立回读原八组/DIS/串号一致、连接释放。此失败不记4.3.3通过，正式发布暂停；未刷4.3.3、未提交/tag/Release。
- 4.3.3源码离线full门禁最终43项通过/0失败，Host6237/0；10分钟mock事务48轮600.2秒通过，序列号与真实NimBLE安全前置专项通过。Pages首跑缺本地playwright依赖；安装锁文件依赖后缺对应Chromium，安装等待无输出超5分钟中止。隔离依赖改用预装Chromium匹配的playwright1.52.0，原9组浏览器入口和full原断言通过；锁文件未改，锁定1.64.1的浏览器运行仍未完成，不能冒充同依赖验收。

### 已提交的会话安全修复（历史验收）
- 鬥骑FTMS配对循环：本项目bt组件编译期关闭持久绑定分支，接会话安全存储ENOENT回调；保留SC Just Works与两种Profile的Write Encryption，不新增NVS绑定或降低认证。
- 华为手机实测：1次连接/0次断开，SC加密开启；控制写入24次Status0、Request/Start响应正确，FTMS通知去重340条/356.973秒，无配对失败、无新增退出；用户确认正常连接。后续0x11请求正常返回Not Supported，App读数及其他场景不扩大验收。
- 构建、Host6237/0、生产专项和15轮/180.5秒mock通过；Windows首次配对/ERG320W实测324W/Stop通过，后续GATT Unreachable与配置E2E未执行写入的失败保留。专项接质量/quick/full/双板构建；本轮不升版本或发布，详见[会话加密修复验收](docs/dev/46-qidou-session-security-fix.md)。

## [4.3.2] - 2026-11-07

### 发版后实测（2026-11-07）
- BINAVI 码表实测通过：可以连接本板，功率与踏频数值稳定连续。同期板端 45 秒采样 CPS/CSC/HRS 各 34 帧，功率 278 W、曲柄累计 1064、心率 161 bpm，MTU 64。
- 心率一项码表侧未显示；板端 HRS 通知正常，属码表不取该路（CPS 协议无心率字段）。按用户决定不再追究，不列为固件缺陷。
- 默认 mask `07` 已满足"功率里带踏频"：CPS 自身携带曲柄累计与事件时间，兼容位 bit3 无需启用。结项说明见 [BINAVI连接问题结项](docs/dev/45-binavi-connection-closeout.md)。

### 发版
- 固件版本元信息统一为 4.3.2（BOOT/App/DIS 与门户固件名同步），Git ID 与构建时间单独保留。
- 本版为预发布测试版：连接层修复已在实物验证，BINAVI 码表侧功率与踏频已由用户实测通过，心率项按用户决定结项；其余未验收项见 release notes 已知限制。

### 上线前端到端复跑与发版准备（2026-11-07）
- 浏览器回归首次可执行即抓出真实缺陷：Pages 配置页“踏频随功率”复选框把判断表达式当字符串传给 `configCheck`，非空字符串恒真，mask7 设备初始即勾选 bit3（立刻置脏、保存会静默写入 bit3）。改为布尔表达式后 light/dark 全部通过。
- 含修复双板候选重建各 1138832 字节；generic-c3 烧入 `verify OK (digest matched)`，新固件上八组配置 E2E 与两次独立扫描连接状态机 PASS，E2E 前后回读 `equal_original True`/mask `07`/meta 稳定/连接释放。
- Linux 侧主机单测 6237 通过 0 失败；Windows 因缺 C 编译器失败的两项在 Linux 复跑通过；门户 runtime/faults 补齐 ESP-IDF cJSON 后通过；Node 侧 playwright@1.52.0 + 预装 chromium-1169、Python 侧 playwright==1.52.0 后三项浏览器回归通过；docs 门禁 79 通过 2 警告 0 失败。
- 未提交、未推送、未改正式版本号；BINAVI 三路读数、兼容位窗口内长时验收、双板正式产物与每板 P0、发布授权仍未闭合，统一清单见 `tests/reports/binavi-release-prep-20261107/release-todo.md`。

### BINAVI踏频随功率候选与本轮核对
- 新增默认关闭兼容位0x08，领域配置/引擎/NVS归一化、BLE GATT与广播、设备门户接线；骑行功率+踏频兼容态不暴露CSC，CPS曲柄字段保留、HRS按原位，跑步不变。原mask7/schema14/Core长度不变，Host6237/0与7项专项、双板构建通过。
- 电脑mask15真实发现CPS/HRS/FTMS/DIS、无CSC，12包CPS换算89–90rpm且广播无CSC；generic候选应用1138416字节已烧入并本轮verify一致。m5stamp只构建，不算双板实物通过。
- 用户无本板三路读数；实际人工会话晚于14:39自动恢复约2分钟，不能算兼容态有效测试。目标已保存pwr建链/MTU64/服务发现，约43秒后码表主动关闭并转另一功率设备，未见旧15秒timeout；建链不冒充数值显示通过，HR40正常不算本板HRS通过。
- 只读恢复核验电脑CPS17/CSC17/HRS18通知、退订安静，重启前后八组与原快照一致；当前留新WARN compat候选且兼容位关闭，不是退回旧应用。全片旧备份digest差异未定位，不声称确定为NVS变化。
- Pages配置表单补“踏频随功率”复选框并并入`broadcast_mask`（原只重组bit0–2会丢弃bit3），校验改为`cadenceWithPower`字段驱动，避免依赖DOM；新增常量一致性与监控页运行时断言。
- 设备门户`app.js`：取消功率/踏频时清除兼容位勾选，“至少一项广播”改为只统计真实数据位，保存校验拒绝孤立兼容位；双板重建1138832字节，generic已烧入并verify，八组配置回读不变。
- 文档门禁由78通过/2警告/1失败转为79通过/2警告/0失败：按新门户重新生成手机离线手册，并修正`sync_user_docs.py`在Windows把CRLF误判为漂移。Playwright浏览器回归仍缺资源未执行。
- 临时A/B工具补窗口截止/ready恢复失效、取消及恢复失败非零退出；4项离线故障注入通过，历史测试替身时钟失败保留。未再运行实物写入、不改正式版本、不提交推送发布；未完成项详见 [核对结论](docs/dev/44-binavi-connection-fix.md)。

### 连接修复版上线前准备（本地）
- 连接恢复回归接入质量/quick/full和双板构建；配置E2E禁缓存、精确目标、Meta fence、可选ROMrun及取消异常恢复，原八组断言不放宽；重连保持期间断开拒绝；发布图像清单POSIX路径修正。
- 新双板WARN构建0错误，Linux定向21步/Host6233/0/mock15轮与Windows工具回归通过；真实配置完整E2E最终复跑/原配置NVS恢复及两次独立8秒重连通过。首次超时和WinRT取消日志保留，取消后独立写入前快照恢复已核验。
- 本轮本机三路五分钟各300条、独立复连60秒各60条，失败计数0/退订安静；只读实物app verify与最终原配置/DIS一致。源码摘要过期版本修正、文档聚合79PASS/2WARN/0FAIL。
- **BINAVI功率最终验收未通过**：用户仍只有踏频，目标cbsc→cad46秒无旧15秒超时，未有本板pwr会话；另一设备pwr成功不归本板。不新增发现模式、不切mask1，不宣称可正式发布。发现/角色与完整产品验收保留待办。
- 本轮重新授权上线准备/实测，下节“停止排查/不再写入”为历史收尾轮。无新协议/身份/校准改动、不改版本号、不提交推送发布；最终结果见44报告最新章节。

### BINAVI排查收尾决策（历史）
- 保留`main/ble_bikepower.c`连接确认/订阅交接最小修复、生产函数恢复回归及原标准契约适配，不追加未经验证的GATT/身份/版本格式/校准变更。
- 首次功率发现、同地址多角色与cad保存/详情显示拆分为后续独立问题；当前无线实测只覆盖已记录窗口，未完成全面耐久/三角色验收。
- 临时诊断已恢复为WARN候选、原八组mask7与身份一致，收尾复核无诊断主源残留/本任务进程；不再设备写入，不提交、推送或发布。

### BINAVI活跃连接与订阅状态修复（本地候选）
- `main/ble_bikepower.c`：仅在Host仍有真实外设连接时接纳远端特征错误status26，真实失败不放开；支持通知订阅早于CONNECT确认，重复确认不重置控制/订阅，隔离异句柄断开与活跃连接中的广播完成事件。
- `tests/test_ble_connection_recovery.py`：原生产函数ASan/UBSan回归，覆盖Host不存在/角色错误/无句柄/真实失败、早到订阅、重复确认、逐特征通知及退订、断开/复位。
- `tests/test_ble_standard_contract.py`：仅补Host描述符替身和新helper抽取，原生命周期断言保留。当前离线门禁、构建、应用区verify、CPS/CSC三阶段、八组完整事务/重启/恢复与两次独立重连通过；版本仍4.3.1，独立候选按镜像hash区分。续查目标BINAVI踏频101秒无超时、第二次17秒后正常关机；临时去CSC/HRS对照成功pwr/BLE107秒并保存，原八组恢复并重启核验。三路同连通知与DIS非空通过，列表/详情、混合多角色/心率及完整校准待证据；FTMS未配对ATT0x05未放宽认证。未提交或发布，详见 [验证](docs/dev/44-binavi-connection-fix.md)。

### BINAVI临时详情读取诊断（已撤回）
- 隔离静态日志环与NimBLE标准读入口仅记录字段/长度/rc，主源码、共享工具链、GATT和身份不变；当前4MB候选备份实物verify、INFO构建和诊断/原业务离线回归通过。
- 码表已保存功率条目在原mask7混合模式pwr/BLE重连122秒无超时；厂商9字节、序列号15字节、固件17字节、软件5字节读取rc0，未观察到名称/型号读回调，详情仍空白，客户端具体环节尚未证实。
- 用户上传详情页确认目标ID正常，实际缺失为制造商/软件版本/型号/序列号四项，该页无名称字段；校正文字口径，原图纳入本地私有证据。没有新增设备写入。
- 临时镜像已撤回，完整WARN候选备份恢复verify匹配，原八组/身份回读一致，连接和串口释放。没有永久服务/身份/校准变更或提交发布。

### BINAVI HR40只读信息对照
- 精确名称锁定用户指定心率设备，标准DIS Read无业务写/订阅/配对；制造商、软件/固件/硬件非空，型号/序列号/SystemID/PNP未提供。电脑连接已释放。
- 新码表日志同一HRM/BLE设备内部已有制造商iGPSPORT与软件V1.01，截图软件仍`--`；区分收取与显示，不能将全部详情缺失归为固件字段未提供。未追加任何服务/身份/版本格式改动。
- HR40连接中补测：用户确认数据正常，BLE84秒无断开直到正常关机，详情页软件版本仍`--`，排除仅离线状态解释；新版原图和字节日志已保留。无新烧录、配对、订阅或业务配置写入。
- 码表对照连接约11秒后reason0x08异常断开，非长期稳定参考；新增多功率设备切换/CONNECT_FAIL为非受控日志，不混并为旧15秒超时根因复现。

### Pages 配网引导与提交部署
- 主设备演示明确“长按 + 二次确认 · 开启 WiFi 配网”，说明满2秒松开、3秒内再按才开启设备热点；补充手机连接、无互联网保持连接、进入192.168.4.1、保存成功后关闭热点与续期。
- 新增“看手机配置演示”入口，切换到原手机演示并暂停隐藏设备动画；当前Pages与设备配置页区分，演示不修改真实设备。离线页面同步。
- 用户已确认将本次及前两轮Pages改动提交到main并部署，使用原GitHub Actions/Pages链路；此前未提交/未部署描述是本地实施阶段记录。固件与热点生产页面不变，不发布固件、不烧录。
- 提交前单元46项、兼容模型23项、相关Pages浏览器与静态/站点回归通过；首次单元被旧演示术语约束拦截，改为“BikePower设备”后复验通过，保留断言。
- 手机生成来源与独立HTML同步当前生产/mock数据，截图前完整滚动至iframe；原控件精确/像素10阈值/坐标触屏保存断言保持，本次专项0像素差异且触屏通过。此前本地触屏失败证据保留，不将自动化通过等同真机/Safari验收；当前CI/部署查对应提交的Actions。

- 最终完整`npm run browser --prefix tests/web-flash`通过，包含采集、七路由、实际刷写组件无硬件流程、教学、手机触屏、遥测、桥接与解析；未跳过原用例。

### Pages 移动首页精简（本地预览）
- 根据截图移除“第一次使用 / 电脑安装”等六个重复二级教程区，而非仅删除 FAQ 标题；主设备按键和手机操作演示保持。
- 改为项目介绍、主操作演示、四个使用场景与电脑入口；双主题、复制/分享链接、固件与页面更新信息保留，离线版同步。
- 教学双主题六宽度、主操作演示双主题四宽度及离线无网络、新采集双主题、桌面七路由、页面契约与来源一致性通过；新增顺序/锚点/旧教程无残留和主题切换断言。旧缩放 iframe 触屏失败不在本轮修复范围，详见 [移动精简记录](docs/dev/42-cycling-compatibility-capture.md#移动首页继续精简)。
- 未改桌面业务、固件、热点配网页、BLE 或 NVS；本轮未提交、推送或部署。

### 鬥骑空序列号兼容修复（2026-11-07，真机复测候选）
- `main/ble_bikepower.c`：NimBLE 启动前用出厂 eFuse 标识生成稳定非空默认序列号，保持已有 DIS 覆盖优先；不在 GATT 回调中查芯片，不新增 NVS 键。
- `main/bikepower_config.h`：集中定义序列号前缀、字节数和格式；版本仍 4.3.0，以独立镜像 SHA256 区分本次未发布候选。
- `tests/test_ble_serial_identity.py`：生产函数 ASan/UBSan 回归覆盖默认值、失败重试、重复启动与重启稳定、覆盖保留/清空回退、最长字段及读取错误。
- ESP-IDF 5.5.4 编译通过；Host 6233/0、骑行 GATT 与 FTMS/广播/CCCD 生产回归、7项静态脚本通过；门户保存、3分钟 mock 14轮/180.0秒通过。完整 Flash 备份与三段刷写回读通过；重启前后序列号15字节、八组配置/DIS覆盖逐字节一致、CPS/CSC各10条通知通过。
- 用户授权刷写当前 generic-c3；保持原真实桥接配置，新固件按已提交设计仅提供 CPS/CSC、不提供 FTMS。首次测试脚本假设FTMS存在的失败已保留并按配置纠正，未改变设备配置。用户已反馈鬥骑功率计入口可用并授权提交发布；FTMS加密配对、物理按钮/LED、长时App稳定仍待验证。详见 [修复验证](docs/dev/43-qidou-serial-fix.md)。

### Pages 骑行端适配差异采集
- 设备比对主流程改为两侧独立采集、保存与差异解析，默认逐台；提供同时连接尝试与失败保留，单侧JSON导入导出、浏览器刷新恢复。
- 双向GATT服务/特征、属性、能力位、读取值、通知结构与频率差异关联补齐方向；采集未知不误判缺失，身份模板收进折叠区。
- 移动FAQ文字列表移除；教学同步采集/差异/复测流程。23项模型、新采集双主题、既有兼容/解析/教学和站点回归通过，实物边界见 [采集记录](docs/dev/42-cycling-compatibility-capture.md)。
- 未修改固件、热点配置页或协议，不提交、部署、烧录；实际双BLE连接与骑行端兼容未验证，旧手机触屏问题不在本次修复范围。

### Pages 全站布局更新（2026-11-06，本地预览）
- 三分区下拉导航保留七个工具路由、激活态、键盘与外部点击关闭；首页以短介绍和操作演示为主，任务、基础信息、详细目录后置。
- 统一各工具页标题、宽度、间距与控件排版，桌面手机演示采用图文并排；手机保留教学与原状态直链，双主题及金色强调保留。
- 离线手册同步样式顺序，新增全站版式回归接入浏览器测试。单元46项、静态契约与站点14项通过；最终验证和未覆盖项见 [布局更新](docs/dev/41-pages-layout-refresh.md)。
- 未修改固件、BLE协议或设备热点配网页；本轮不提交、部署或烧录。完整浏览器入口未全绿：缩放手机iframe触屏坐标保存失败，保留严格断言，未标记验收完成。

### Pages 操作演示（2026-11-06，本地实现）
- 用户授权提交部署后，分批推送页面功能、测试与 Linux 临时目录兼容修复，同步文档和演示产物；Pages 通过既有 GitHub Actions 链路发布。此前“不提交/不部署”描述为本地实施阶段边界。
- 按已批准方案分为设备操作与手机操作；完整手机机身内运行生产配置页，点击/滚动跟随真实控件，保存等待实际页面确认与输出回读。补充教程同步真实页面。
- 增加独立内存接口、脚本 sandbox/CSP 和会话消息校验；全页单 iframe，暂停/折叠/切换时停止演示轮询。站点构建自动生成屏幕来源，离线手册与独立 HTML 内联同源。
- 已导出真实手机操作 MP4/GIF、设备+手机合并视频和双主题效果图；控件布局、保存事务、扫描/0W/跑步/名称及最终 HTTP 站点验证通过，文档门禁 79 PASS / 2 工作区 WARN / 0 FAIL。iOS/Safari 实物边界见实施记录。
- 根据用户反馈改为动画主导：扩大 LED 光晕与背景照明，主演示提前，15 类补充步骤支持播放/暂停/逐步；说明压缩为短句，用户画面去掉板型和芯片术语，集中展示必要注意事项。
- 用户 Markdown、手机离线手册与 HTML/GIF/MP4 同步；新增灯光范围、热点步骤与折叠暂停验证，Node 模型/会话 46 项通过。
- 参考合宙 CORE-ESP32C3 官方正反面照片绘制板图，明确 BOOT/RST/Type-C/D4 位置；单色节奏仅作教学示意。
- 手册首页按刷写、App/配置、真实桥接、连接排查提供入口；首次阅读不自动弹连接门。桌面和手机共用配网、保存失败重试、0W 校正、网页/App 交接四场景，支持播放、暂停、逐步和键盘练习。
- 手机离线手册同步；交付独立 HTML、GIF、MP4 与效果图。Node 45 项、完整 Pages 浏览器回归、14 项站点测试和新组件视觉扫描通过。
- 本轮未修改固件、烧录、提交推送或线上部署；官方 LED 有效电平与 generic 默认差异、实物灯效和 App 兼容性仍需验证。详见 [演示实施记录](docs/dev/39-pages-operation-demos.md)。

### BLE / Pages 审查缺陷修复（2026-11-06，源码候选）
- 处理历史 BUG-001–011：FTMS Reset 撤权、CPS 未知扩展容忍且已知截断拒绝、真实桥接 CPS/CSC-only、模拟 FTMS 完整速度记录、CSC 字段位置、FTMS 新鲜度更新、八组配置保留及 Meta 一致快照、累计量 64 位饱和、NVS 初始化不自动擦除、变长包原子解析、RSC 同脚步频/步幅。
- 新增 RSC 0x2A55 Set Cumulative Value、FTMS WRITE_ENC/JustWorks、逐特征 CCCD 守卫；单槽控制 mailbox 满槽拒绝，主任务应用后才确认，断连/退订使票据失效。退订释放未发送 indication，不丢在途 ATT 确认。
- 保留相对增加最高 +200%（100W→300W，wire3000）、−50%/±200W/0W/2000W 保护；schema14、私有 UUID 和持久 wire 不变。真实来源按配置固定布局，来源切换等下游断连后重建；模拟回退不重新声明 FTMS。
- 当前最终验证：严格全量门禁 120 PASS / 2 工作区 WARN / 0 FAIL，含 ESP-IDF 5.5.4 构建；Host6233/0、NVS sanitizer3589、控制/CCCD/mailbox 专项、Chromium 双主题与异常回归通过；mock耐久15轮/182.0秒。最后退订清理已完整复跑门禁及生产专项通过。
- 源码三批 `b33eeb2`（BLE核心）、`ee65b6a`（Pages）、`2f2611a`（测试门禁）已正常提交并逐批立即push；候选app `0x1158e0`，仅构建不分发。本次文档批同步事实。
- 正常分批提交后立即 push，不烧录、不打 tag、不创建 Release；固件版本仍4.3.0。当前源码通过不等于实物配对、空中CCCD、flash断电、第三方App或PTS认证通过。下方“未提交/不提交”文字保留历史阶段，不代表本轮最终提交状态。

### 桥接百分比上限（2026-11-06，未提交）
- 按用户确认的相对增加语义，百分比偏移最高 +200.0%，即总倍率 300.0%；−50.0% 下限、±200W 瓦数偏移和 0–2000W/0W 保护不变。
- 固件常量、门户输入/滑杆、Pages 显示与采集、mock 校验同步；`bridge_percent_x10=3000`，旧 1500 仍表示 +50%，BLE wire/schema 不变。
- 验证：Host 6233/0 与桥接严格 ASan/UBSan 通过，生产 NVS 3589 断言、门户三宽度保存刷新、Pages 13 类事务/重试通过；严格全量门禁 117 PASS / 2 未提交 WARN / 0 FAIL，无依赖跳过；固件 app `0x1152e0`、factory 余量 72%。
- 新增计算、BLE/JSON 往返、超界拒绝、双槽保存重载与手机桌面刷新回归；旧固件最高 +50%，仅改网页不能扩大固件能力。本轮不烧录、不提交推送、不发布。

### 审查修复提交前复验（2026-11-06）
- 用户授权测试通过后提交；`05a8627` 配置、`2c4b0fc` 存储、`ebc26a7` 测试工具已分批推送，文档批同步记录。
- 当前源码复验：严格离线门禁 117 PASS / 2 工作区 WARN / 0 FAIL，无依赖跳过；NVS sanitizer 3584 断言、Host/严格 sanitizer 6233/0，ESP-IDF 编译 app `0x115320`、factory 72%；mock 15 轮/180.9 秒正常退出。
- 没有烧录、tag 或固件发布；下方修复轮未提交描述仅保留当时历史，真实 flash/无线/第三方 App 验收仍未执行。

### 持久化稳定性加固（2026-11-06）
- 新增 config_snapshot/persistent_store：完整配置与 DIS 双槽显式编码、CRC32、代次和提交标记；候选回读后提交，失败/损坏整体回退，提交不确定闭锁保存。
- nvs_store 旧多键布局改为只读迁移，旧 DIS blob 保留；门户和单独身份修改均与当前配置联合保存，不删除旧键、不镜像后续新值。
- 新增生产存储 ASan/UBSan 故障回归，覆盖六阶段失败/截断/模拟断电、首次迁移、腐败/回绕、容量与 1000 次保存重载；没有真实 flash 掉电证据。
- 本轮最终：NVS sanitizer 3584 断言、host/严格 sanitizer 6233/0、严格质量门禁 117 PASS / 2 工作区 WARN / 0 FAIL，编译 app `0x115320`、factory 余量 72%；mock 耐久 15 轮/181.1 秒。
- host 头文件依赖、严格门禁与超时治理；最终结果见 [稳定性报告](docs/dev/38-persistence-stability-hardening.md)。本轮未烧录、提交或发布。

### 项目审查与局部优化（2026-11-06）
- `config_store.c`：完整配置应用在跑步预设后恢复用户步频；名称解析失败不吞掉，严格 Unicode 转义和代理对编码，非法字符串不污染输出。
- `test/test_domain.c`：补四种预设 × 两模式、三类名称十种非法输入及精确长度边界；host/严格 ASan/UBSan 6233/0。
- `tests/mock_server.py`、退出回归及质量门禁：处理继承 SIGTERM 忽略/屏蔽，异步 shutdown 可靠收尾；退出样例通过。独立 review 构建目录加入忽略规则。
- ESP-IDF 独立编译通过，app `0x1157d0`、factory 余量 72%；Node 36/0 与工具台/设备状态双主题浏览器通过。全量门禁、耐久最终结果见 [审查报告](docs/dev/37-project-review-and-optimization.md)。
- 最终全量离线质量门禁 116 PASS / 2 工作区 WARN / 0 FAIL，原五项依赖跳过补跑通过；文档事实/63 份链接及 diff 格式通过。
- 三分钟耐久最终复跑 15 轮、180.1 秒、exit 0，报告正常落盘；首轮业务通过但收尾失败保留为失败证据。
- 高优先级残余：多键 NVS 写入没有跨键事务回滚，需独立存储迁移和掉电回归；本轮不宣称持久化原子性。未烧录、未提交推送、未发布，不能沿用历史实物 PASS。

## [4.3.1] - 2026-11-07

### 修复
- 默认 DIS 序列号改为稳定非空的出厂标识派生值，保留用户已有身份覆盖；避免骑斗设备信息初始化停在空序列号读取。
- 华为 P50E / 骑斗 2.6.6 用户复测确认可用；反馈不代表严格单变量A/B或所有App认证。
- 版本元信息统一4.3.1，通用C3正式构建与新Git身份绑定；保留原配置，不擦除NVS。真实桥接CPS/CSC-only、模拟FTMS与既有存储/CCCD修复随当前已提交源码发布。
- 前轮6233 host断言、序列号ASan/UBSan、BLE标准与3分钟mock、串口回读及配置保留已验证；本版本发布门禁和核心E2E结果以Release随附test-report.md为准，不沿用旧镜像PASS。
- 仅发布generic-c3；M5Stamp、物理按钮/LED、手机配网及其他App只有本版本实际证据明确通过时才记为通过。

## [4.3.0] - 2026-11-06

### 设备状态与真实遥测（2026-11-05）
- Pages 增加 `device-status-mobile.html` 手机原型在线预览，复用单文件离线版；右上角数值、占比、主题和详情交互支持 320/390px，所有数值明确为演示数据。
- 常驻指标改为右上角主题按钮左侧的小字：堆余量与空闲占比、CPU 忙碌与空闲占比、板端信号与连接间隔；点击打开原详情窗口。手机保留紧凑顶栏，浅深主题和完整网页浏览器回归通过。
- 新增独立只读 BLE 四组快照：同口径堆、CPU/主任务窗口、板端 RSSI/连接参数、发送计数；20 字节 MTU 23 兼容，订阅/断开/stop 受现有通知生命周期保护。
- CPU 默认启用 FreeRTOS esp_timer 运行统计，不扫描完整任务表；Pages 内存/CPU 百分比、占用条、真实趋势、常驻栏和独立浮窗共用一份连接。手机支持状态直链，蓝牙仍取决于浏览器能力。
- 新增 C 人工真值与实际 GATT ASan/UBSan、网页解码/并发取消/回滚、手机桌面双主题交互回归和只读真机验收脚本；既有 Host 6115/0、BLE 标准与协议测试通过。详细构建、门禁、部署结果及 `NOT_RUN` 边界见 `docs/dev/36-device-telemetry-verification.md`。

### BLE 能力与稳定性专项复核（2026-11-05）
- `main/ble_bikepower.c`、`main/ble_config_service.c/.h`、`main/bikepower_config.h`：FTMS/配置响应使用 8 条静态预留队列，操作前检查容量，异步 COMMIT 保留响应 token；确认后推进，发送失败终止连接，断连/复位/stop 清理。修正跑步部分掩码的 RSC 静默、稳定骑行 Feature 并补心率能力，桥接目标功率暂不可控返回 Operation Failed。
- `tools/web/ble-compatibility.js`、`tools/web/ble-monitor.html`：补齐控制点/状态与范围诊断、Treadmill 解析与订阅；旧请求只清理自身连接代次，手动连接限制跨刷新保留。
- `tests/test_ble_standard_contract.py`、`test/test_ble_config_service.c`、`tests/ble_selftest.py`：增加跨特征队列、容量/预留/失败/确认、7 种跑步掩码回归并同步固定能力；Pages 21 项及浏览器回归通过。最终构建/门禁与真机边界见 `docs/dev/34-ble-compatibility-recheck.md`。

### BLE 标准一致性补测（2026-11-05）
- CPS Feature 明确非分布式总功率；修正跑步 FTMS 能力位，补齐目标功率/速度范围，统一 HRS/RSC/FTMS 属性。广播改用部分 UUID 列表，增加 FTMS 设备类型，按 UTF-8 边界限制名字为 11 字节。
- FTMS 控制增加订阅、控制权、串行与响应错误处理；严格拒绝空包、额外字节及非法 Stop/Pause 参数。修正启动状态为 0x04，停止/暂停状态携带控制信息；桥接不接受 ERG。
- 新增生产函数 sanitizer 回归，覆盖 Feature/范围、全部现有控制操作、GAP 清理、发送失败及 42 种广播组合；同步 Pages 范围诊断、能力位解析及真机自测。
- Host 6115/0、质量门禁 114 PASS / 2 工作区 WARN / 0 FAIL、quick 操作门禁和 180 秒 15 轮核心耐久通过；双板编译验证通过。真机与目标软件验收、FTMS 配对加密策略仍待完成，详见 `docs/dev/33-ble-standard-test-plan.md`。

### BLE 标准特征与 Pages 兼容性诊断（2026-11-05）
- 补齐 CPS Feature、CPS Sensor Location 与 CSC Feature；能力位只声明曲柄转数，CPS/CSC Measurement 按规范使用 Notify。新增生产 GATT/回调 sanitizer 回归，并同步真机读取与属性检查。
- Pages 增加任意 BLE 软件/码表场景、固定双设备快照、标准/候选/未知诊断、通知证据和 JSON 报告。支持 RSC 与显式私有 UUID 授权；读取失败和授权范围未知不当作设备缺失。
- 目标端实测前释放本站全部标签和在途连接，刷新后保持暂停，结束后允许手动连接；人工结果绑定快照和场景，修改后清除旧结果，导入保留人工证据身份。
- 同步桌面、手机、离线手册及 BLE 技术规范。Host 6115/0、协议与 14 项规则回归、页面交接和双主题检查通过；双板编译 app 均 `0x113b60`，factory 剩余 72%。完整门禁与验收边界见 `docs/dev/32-ble-compatibility-diagnosis.md`。
- 无 ESP32 USB 串口，实际广播/新特征读取、骑鬥/码表连接和长期稳定性为 `NOT_RUN`。当前修改未发布固件或创建 tag。

### 文档与 Pages 治理（2026-11-05）
- README 精简为项目入口，开发流程链接到 Wiki；归档 12 份已执行阶段设计、计划与报告，保留历史镜像和未验收证据。
- 删除五张旧 PNG、九张旧门户截图和十一张重复素材；修正五张 SVG 的共存、按钮、引脚与通知节拍，Pages 只从文档配图来源分发实际引用资源。
- 核对桌面/手机手册的保存应用与独立关闭流程、跑步控制范围、CPS 无名称候选和三设备共享校正；明确正式 Release 与源码候选边界。
- 增加手机离线手册生成与漂移门禁，统一本地/部署站点生成；清除不受 ESP-IDF 识别的 `CONFIG_CCACHE_ENABLE`，纠正 Windows 缓存说明。
- 本轮验证和部署证据见 `docs/dev/31-repository-hygiene-report.md`。历史记录中的旧路径和旧界面描述保留当时口径，归档后的当前入口以文档索引为准。

### 源码残留精简（2026-11-05）
- 删除无生产调用的 C 模板库增删、去重、JSON 序列化和旧单测，保留扫描与身份复制使用的设备信息结构；Pages 本地模板功能继续保留。
- 删除未调用的 `board_get_type()`，同步构建清单和 Code Wiki。
- Host 由 6178/0 变为 6115/0，减少的 63 条断言仅对应已删除功能；桥接生产会话/扫描/主备 ASan/UBSan、板型门禁和双板正式配置编译通过。

### 源码清理与文档治理（2026-11-05）
- 删除已由三设备运行时替代的单设备重试常量、无生产调用接口和只写字段；补接口所有权注释及测试二进制忽略规则。
- 修复未提交主备候选的旧配置空地址越界读取：精确分配 JSON 由 ASan 稳定复现，长度检查后安全拒绝且不污染输出。
- 修复八组 E2E 夹具的空主槽位与身份重复风险；新增备选前补主设备，已有备选只改名称，避免固件压紧或去重造成虚假回读失败。
- 同步三设备/八组语义、JSON 实际接口和用户手册按钮方向及阈值，归档两份已执行计划并更新索引、Code Wiki 与规则。
- 验证：host/ASan/UBSan 6178/0、full 操作门禁 36 项及 3 分钟 15 轮耐久通过；质量门禁 `--no-build` 111 PASS / 2 dirty WARN / 0 FAIL；双板独立编译 app 均 `0x113ac0`，factory 剩余 72%。当前实物验收 `NOT_RUN`，详见 `docs/dev/30-local-cleanup-verification-report.md`。

### 桥接主备恢复与三设备备选（2026-11-05）
- 配置 schema 升级到 v14，桥接模型固定最多三台设备，以“地址类型 + 地址”识别身份；NVS bridge wire v2 兼容读取 wire v1，并保留 v13 单设备到槽位 0 的迁移。
- 新增纯 C `bridge_failover` 和应用层 `bridge_runtime`：冷启动最近成功优先，断连后 60 秒内最多恢复两轮，全部失败后输出完整模拟数据，并每 60 秒轮转定向探测一台已保存设备；自动路径禁止后台扫描。
- 最近成功地址独立保存为连接排序提示；模拟降级只改变运行时实际来源，不覆盖持久配置，恢复成功后自动切回真实来源。
- BLE 配置事务从六组扩展为八组，`0009` 保留主设备和共享校正，`000a/000b` 保存两个备选身份；协议版本保持 1，单组上限保持 48 字节。
- 三台设备共享校正；原始功率为 0W 时固定偏移和比例均不生效。两份合法 0W 通知仍可完成来源确认。
- Portal 增加三设备列表、首选/删除/满容量替换、配置与实际来源、恢复倒计时、立即重试和模拟降级状态；HTTP 任务只读取主任务快照并经 mailbox 投递命令。
- 新增主备状态机、运行时替身、生产会话、Portal handler/mock/浏览器和静态契约回归；host 6175/0、full operation gate（3 分钟 15 轮）、quality gate 111 PASS / 2 dirty WARN / 0 FAIL 和双板构建通过。
- 初轮双板 app 均为 `0x113af0`，factory 分区剩余 72%，当时生成的 merged bin、SHA256 和本地总包不覆盖后续清理源码；旧真机证据因 Git ID 不匹配被正确拒绝，本地构建未收录真机证据。真机多设备接管、重启恢复、低频切回与三方共存仍保持 `NOT_RUN`，未发布、未打 tag。

### WiFi 配置端运动模式交互收敛（2026-11-05）
- 草稿运动模式与设备已应用模式不一致时隐藏旧实时输出，编辑区单栏居中并明确提示 BLE profile 将在保存后重建；保存失败保留草稿和待切换状态。
- 保存按钮按目标 profile 显示“保存并切换到跑步/骑行”；保存成功后恢复对应实时区，反向切换同样不展示旧模式数据。
- 跑步实时区统一为速度、步频、`RSC / HRS / FTMS`、跑步广播和本机会话语义；配置段编号连续为 01/02，运动及分段按钮同步 `aria-pressed`。
- 配置 schema 与当前/最低空闲堆改读现有真实接口，移除 `schema v12`、`96.4 KiB` 硬编码值。
- TDD 浏览器回归覆盖 320/390/1440、保存失败/重试、正反 profile 切换、桌面 760px 阅读宽度和动态诊断；quick 操作门禁通过。内联资源 74,932 bytes，较基线增加 2,546 bytes，未修改 API、NVS 或 BLE 协议。

### 当前功能稳定性与异常覆盖（2026-11-05）
- 新增门户三屏宽 HTTP 故障 E2E、Pages 实际响应监听与事务异常/恢复重试，以及生产 HTTP handler/cJSON ASan/UBSan 故障回归；接入操作与质量门禁。
- 修复 Pages BEGIN/COMMIT 写失败遗留响应等待器；断连及时释放，提交结果不确定时提示重新连接核实。
- 门户保存响应丢失提示结果待核实，回读配置保留草稿和错误提示；设备明确拒绝保存时不误标未知结果。
- HTTP 拒绝小数 revision，缺少 applied 的成功回调按保存失败处理；协议、配置字段和 NVS schema 不变。
- 修复设备门禁直接 BLE 自测忽略显式板型、受根 sdkconfig 影响误判 DIS 的问题；双板/双 profile 命令契约与真机显式板型诊断通过。
- 最终验证：质量门禁 110 PASS / 2 dirty WARN / 0 FAIL、host 6146/0、full 与 3 分钟 17 轮核心流程、双板构建和既有网页回归通过；通用板新镜像双 profile/NVS/重连及 308.2 秒/258 条 CPS 耐久通过，完整配置已恢复。真实热点/功率计共存、M5 实物与人工项仍待验收，详见 `docs/dev/25-stability-exception-test-report.md`。

### 手机手册内容收敛（2026-11-05）
- 删除重复的桌面工具功能介绍，快速上手改为具体步骤和详细章节入口。
- 连接 WiFi 后优先使用自动弹出的配置窗口，未弹出才手动访问；同步 Pages、离线手册和快速上手文档。

### Pages 分区、动效与移动手册（2026-11-04）
- 工具按上手、设备、诊断分区；设备配置拆为身份、桥接、骑行、跑步、资料、按钮灯效，非当前运动参数折叠且保存时保留。
- 手机手册新增按钮四场景播放/暂停/逐步演示、配网、真实桥接、跑步、排障与人工勾选自查；减少动画和页面不可见时停播。
- 两端页底显示独立页面构建时间与提交号；正式固件版本仍来自 Release，加载失败不显示候选版或伪造时间。
- 验证：页面功能与刷写生命周期 `36/0`、站点生成 `12/0`、十二种布局交互与两主题桥接配置回归通过，页面静态门禁通过。Pages `41866576241` 于北京时间 2026-11-05 00:26:09 部署成功；公网双主题手机/桌面交互、页脚元数据及 0 JS error 通过。真机及 Safari 未测试；独立部署不代表工程 CI 全绿。

### 自动优化收口（2026-11-04，未发布）
- 拆分 `main/ble_config_service.c/.h` 管理六组配置 GATT 和事务，运动服务 API、UUID 与 schema 保持兼容。
- 统一通知整体快照与 GATT 缓冲读取，生命周期单值使用 C11 原子；应用 mailbox、来源发布和 radio_ctrl 单主任务所有权明确。
- 门户 JSON 容量集中管理，HTTP 独占共享输出区；容量不足返回合法错误 JSON。关闭/续期/done/重启取清统一短锁，done 锁外调用并隔离旧代次。
- 增加生产配置回调、通知快照、实际 cJSON 门户 ASan/UBSan 回归；维护工具支持分层门禁、源码事实摘要和 Markdown 锚点校验。
- 同步 300 秒规则、短固件名和模块文档；归档三份已完成设计/计划，完整验证与镜像身份见 `docs/dev/22-automatic-optimization-report.md`。
- 清理已不参与构建且无调用方的旧模板存储 `.c/.h`，移除当前文档过时接口；不擦除历史 `ble_tpl` 数据。
- generic-c3 本轮独立镜像完整真机门禁通过，307 秒耐久、258 条 CPS，扫描/连接/空通知失败均 0；原配置恢复，证据标记 dirty 并绑定 SHA256。
- 修复宿主机 C11 harness 缺少 POSIX `strnlen` 声明导致的 GCC 编译失败；四个入口增加 `_POSIX_C_SOURCE=200809L`，本地 GCC 告警检查及 macOS ASan/UBSan 通过，后续基线 `5c97e96` 的远端 CI `41867471119` 成功。

### 文档治理（2026-11-05）
- 将已执行完的自动优化与稳定性异常计划归档，报告保留当前验证结果与实物验收边界；同步索引及测试入口。
- 更新旧报告中的 CI 排队状态，保留历史失败与后续成功的各自身份；提交源码不改变 dirty 镜像证据，不视为正式固件发布。

### 核心门户与真实功率桥接（2026-11-04，未发布）
- 代码可提交与合并；候选固件须用户手动验证并明确批准后才发布，自动测试结果不替代手动验收。
- 新增纯 C CPS 完整可选字段解码、曲柄回绕及踏频有效性判断、两样本门槛、3 秒过期与断线清零。
- 校正支持原值、±200W 偏移和 50.0–150.0% 比例，保留 0W 保护；真实功率驱动可选模拟心率，不混入模拟功率或踏频，拒绝 ERG 目标。
- 配置 schema 升级 v13，保留 v11→v12 FIT 默认迁移；BLE 第六配置组与 NVS 共用显式小端 blob 编码，原五组布局不变。
- 上游使用静态会话，读取 DIS、确认 CCCD 订阅、限时测试和退避重连；应用主循环统一输出，HTTP/ BLE 通过 revision 事务保存，失败不提前修改运行状态。
- 重写明亮核心门户，固定模式与机器人共用区域，自定义内收敛；首次桥接默认关闭心率，支持有效 DIS 字段复制和名称选择；配网默认 300 秒，仅显式续期。
- 文件名精简为 `<板型>-v<版本>.bin` 和 `bikepower-c-v<版本>.zip`；Git ID 保留在 manifest，Pages 兼容历史长文件名。
- Pages NVS 编辑器增加真实/模拟来源和原值/偏移/比例校正；修复保存时覆盖桥接草稿及脏状态误报。保留已有绑定，缺少 Bridge 特征的旧固件仍保存五组；浅暗主题浏览器编辑、事务与移动引导回归通过。已随 `5305a04` 部署。
- 离线验证：host `6146/0`、桥接领域 suite、13 个 BLE 固定向量、会话/扫描 ASan/UBSan、压缩页面 320/390/1440 交互、3 分钟 17 轮耐久及 full operation gate 通过；修复后 quality gate 101 项通过、0 失败。真机结果另见本轮报告。
- 真机发现并修复配置事务内联造成的主任务栈溢出：单主任务事务工作副本静态预分配，主入口栈帧 2592→560 bytes；烧录脚本启用启动致命日志检查，双平台正式构建显式关闭自动配网测试开关。详细结果见 `docs/dev/17-core-portal-bridge-test-report.md`。
- generic-c3 正式镜像启动、骑行/跑步、六组配置事务/NVS 重启、GATT 重建、双次重连及 302.2 秒耐久通过，259 条 CPS 通知且扫描/连接/空通知失败均 0；完整原配置已恢复。配网 HTTP 与真实上下游桥接共存因热点关联失败及缺少真实功率计未覆盖，M5Stamp 仅编译验证。

### Pages 工具台亮 / 暗双主题（2026-11-01）
- `tools/web/ble-monitor.html` 新增 AI Hero light 令牌（`:root[data-theme="light"]`），暗色保持墨黑 + 琥珀金。亮色下 `--accent` 变为深琥珀只用于文字与线条，实心金按钮统一走 `--accent-fill: #f5c451`，金色实底上的文字两种主题都保持墨黑；功率 / 踏频 / 心率 / 速度信号色在亮色下加深以保证白底对比度。
- 切换入口：桌面顶栏「帮助」左侧、移动端引导页顶栏各一个日 / 月切换按钮；帮助菜单新增「主题跟随系统」。默认跟随系统 `prefers-color-scheme`，手动选择写入 `localStorage`（`bikepower.theme.v1`）后覆盖系统设置，多标签页同步；首帧前由 `<head>` 小脚本定主题，不闪屏。
- 覆盖范围：连接门、右上角连接胶囊、实时读数与曲线、IDE 侧栏 / 底部面板 / 状态栏、确认弹窗、手册与灯箱、新手引导遮罩、刷写页与 ESP Web Tools 刷写弹窗（改为读取主题变量，可穿透 shadow DOM）。
- 验证：`tests/check_ble_monitor.py` 新增亮色令牌、切换入口、偏好 key、跟随系统、ESP 弹窗取色，以及“暗色表面色只在令牌中定义一次”回归；Playwright 亮 / 暗两主题 × 7 个工具页 + 连接门 + 移动引导页无横向溢出、同屏实心金按钮 ≤ 1、切换 / 刷新保持 / 恢复跟随系统 / 系统实时切换、页面 0 JS error；注入 Web Bluetooth 假设备验证亮色下真实解析与曲线渲染路径。真机 BLE 与 Web Serial 刷写未在本次变更中重新执行。

### 发布验证（2026-11-06）

- 版本决议：HEAD `ab9062a` 相对 `v4.2.1`（`e8acb35`）领先 45 个提交且含实质固件改动，故取 **4.3.0**，不与既有 tag 同名复用到不同字节。
- 构建：清理旧根 `sdkconfig`（备份为 `sdkconfig.stale-4.2.1-*.bak`），由 `sdkconfig.defaults` + `CONFIG_BOARD_GENERIC_C3=y` 生成配置，产物 `0x1155f0`（1136272 字节，app SHA256 `2ce668bca569b3a32d3b1a34fddf0a3ff73b66a8ce36d51c4fae477f259fc132`）；核对项全 PASS（4.3.0 / esp32c3 / MAX_CCCDS=16 / 运行统计与 esp_timer 开启 / 4MB / 未误选 M5Stamp / HEAD=ab9062a）。构建日志仅有 NimBLE 第三方 `key_rc` 未使用告警与 ESP_ROM_ELF_DIR 未定义提示。
- 合并与烧录：`merge_bin` 生成 `generic-c3-v4.3.0.bin`（1201808 字节），按 `write_flash 0x0` 单文件烧录后分段回读，bootloader / partition / app 三段 SHA256 与源产物一致。整段 `verify_flash` 会跳过 NVS 0xFF 空洞而误报，故改用分段比对。
- 门禁：`check_config_consistency.py` 282 通过 / 0 失败；host 6115 通过 / 0 失败；BLE 标准契约、协议向量、桥接生产会话 ASan/UBSan、遥测人工真值通过；门户三档宽度（320/390/1440）保存失败/桥接/运行断言通过；Windows 侧 14 项静态与 mock 门禁 exit=0；10 分钟核心流程耐久 46 轮通过。
- 真机（generic-c3 / COM204）：串口启动无致命异常；骑行五服务、DIS、标准特征、FTMS Feature、CPS 通知、FTMS-CP 响应、ERG 收敛与 Stop/Pause 通过；双次扫描/连接/断开通过；5 分钟耐久 10 轮 324.4 秒、204 条 CPS、扫描与连接失败 0、空通知轮次 0；新增遥测四组通知、CPU、RSSI、堆（>80KiB）、退订与双次重连通过，45 秒探针 boot id 不变；八组配置读写、错误路径、NVS 重启持久化、GATT 重建与恢复全部通过。
- 已知限制与未执行项（如实记为 `NOT_RUN`）：跑步 RSC/FTMS 真机、门户手机端、按钮短/长按、LED 灯效、WiFi 二次确认、Zwift 与跑步 App 联调未在本轮执行，其中按钮/LED/手机端需人工确认。
- 环境注意事项：Windows 以已配对身份自动重连开发板时会占用唯一外设链路并导致停止广播（其他主机扫描/连接失败），测试采用复位后立即抢占连接规避；板载 DIS 身份覆盖（NVS `bp_ident`，当前 `PM_2.97_251011`）会使 DIS 固件版本偏离编译值，验收时临时清空并在测试后原样写回。上述均为设备/主机侧状态，不影响镜像内容。

## [4.2.1] - 2026-10-30

### Pages IDE 式工作台、固件默认最新 + 历史版本回滚、WiFi 配网页品牌统一（2026-10-30）
- 固件刷写默认最新、支持回滚：`scripts/tools/prepare_web_flash_site.py` 除最新 Release 外，额外拉取最近 `--history`（默认 6，最多 12）个正式 Release，逐个校验 SHA256 后镜像到 `firmware/<tag>/`，并生成 `firmware/releases.json` 版本索引；最新版仍写在 `firmware/` 根目录，`latest.json` 保持兼容。GitHub Release 附件下载地址不返回 CORS 头，ESP Web Tools 无法跨域读取，所以历史版本必须部署时镜像为同源文件。单个历史版本校验失败只跳过并记录在 `skipped`，不阻断最新版部署。
- 刷写页改为「左侧版本时间轴 + 主窗口」：默认选中最新版（绿色「最新」标），点击历史版本切换为琥珀色回滚态，显示「比最新落后 N 个版本」与降级风险说明，必须勾选「我了解风险，确认回滚」后才出现刷写按钮；板型选择只列出该版本真实存在的板型（如 v4.1.1 含 M5Stamp C3）；可展开查看该版本发布说明；一键「回到最新版本」。
- 图示与动画：刷写页新增刷写过程动画（数据沿 USB 线流入开发板、进度条与 LED 由琥珀转绿、三步说明轮播高亮），STEP 2 附浏览器串口选择弹窗的真实截图（可点击放大）；遵循 `prefers-reduced-motion`。
- IDE 式外壳：所有工具页首屏只放「主窗口」，子功能改为常驻窗口——底部面板（GATT 服务 / 开发板 NVS 配置 / 模板库 / 事件日志四个标签，带计数和未读提示，可拖拽调高、双击最大化、`Ctrl+J` 收起）+ 底部状态栏（BLE 连接、设备角色、通知间隔、多标签页、固件最新版与可回滚数、窗口开关）。布局记忆在本浏览器。手册页不显示面板，保证阅读。
- 实时监控 `#/monitor`：PC 首屏一屏装下「设备侧栏 / 功率主读数 + 曲线 + 统计 / 会话证据侧栏 + 底部面板」，不再需要整页滚动；两侧栏可用 `Ctrl+B` / `Ctrl+Alt+B` 或状态栏按钮收起，收起后保留竖向展开条；设备身份（DIS）移入左侧栏，GATT 服务列表与 NVS 配置编辑器移入底部面板。
- 合并与拆分：原「实时监控底部已保存模板卡」与「比对页模板卡」合并为全局「模板库」面板；原页面最底部折叠的「事件日志」改为全局面板；比对页默认打开模板库，刷写 / 健康检查 / ERG 默认打开事件日志。窄屏（<1100px）自动回退为原有纵向流式布局。
- WiFi 配网页（`main/web/`）：品牌字标与 Pages 统一为「Bike + 橙色 Power」、同一图形标与字重；「在线升级」主地址改为官方 Pages 刷写页 `#/flash`（默认最新，可回滚），easyhey 保留为备用入口。
- 验证：`tests/test_prepare_web_flash_site.py` 新增历史镜像 / 去重 / 单版本校验失败跳过 / 输出目录穿越拒绝 / 无 Release 空索引 4 项（10/10）；用真实 GitHub Releases 演练生成站点：v4.2.0 + 可回滚 v4.1.3、v4.1.1，共 7.0 MB。`tests/check_ble_monitor.py` 新增时间轴 / 回滚确认 / 面板 / 状态栏静态门禁，以及版本索引归一化与路径安全 Node 运行时回归。Playwright 新增 36 项（默认最新、回滚确认、板型切换、同源 manifest、首屏无整页滚动、面板切换、快捷键、拖拽调高与刷新保留、手机回退），原连接门与比对写入两套 E2E 回归全部通过，页面 0 JS error。真机 Web Serial 刷写历史版本需在 Chrome / Edge 中连接开发板确认。
- v4.2.1 发版验收：host `6144/0`、全量 operation gate、clean build、generic-c3 烧录与串口启动、BLE 五服务/四路通知/FTMS ERG、配置五组读写与错误事务、NVS 重启持久化、GATT 重建、广播掩码及双次重连通过。WiFi Portal 真机验收因连接设备热点会中断当前发布网络，经用户明确豁免并标记未覆盖；物理按钮与 LED 灯效未执行，不计为通过。

### Pages 蓝牙主连接：进站连接门、右上角常驻状态、手册首页与比对角色识别（2026-10-30）
- 交互模型：参考 Web3 钱包站点，进站先弹出「蓝牙连接门」，主按钮为「连接蓝牙设备」；已授权设备直接列出、点击免弹窗直连，刷新时自动重连上次设备（连接门显示自动重连态，失败回落手动选择）。连接成功后表盘锁定、信号点沿弧线飞入右上角，默认打开使用手册；深链（如 `#/compare`）进站则回到原工具页。可「先看手册，稍后连接」，本会话不再弹出；`#/flash` 进站不弹。
- 右上角常驻连接胶囊：未连接 / 连接中 / 已连接 / 已断开 / 镜像其他标签页 / 浏览器不支持六态；显示设备名、角色（开发板 · 可写入 / 旧固件 / 参考设备）、型号与固件版本；展开详情可跳实时监控、设备比对、写入身份、切换设备、断开或一键重连。移动端保留为图标胶囊。
- USB 串口仅用于刷写：Web Serial 只出现在「固件刷写」页，导航标注 `USB`，刷写页新增作用域说明与「刷完了，用蓝牙连接」入口；开始刷写前断开 BLE 时不再触发自动重连。
- 手册首页化：打开站点默认进入使用手册，首屏新增蓝牙状态条（按开发板 / 旧固件 / 参考设备推荐下一步）与六个工具入口；各工具页支持 `#/manual` `#/flash` `#/monitor` `#/compare` `#/inspector` `#/health` `#/erg` 与 `#chNN` 独立链接；新增第 16 节「网页工具台 · 设备比对与模板写入」。
- 设备比对角色识别：只看 GATT 私有服务，不看可被改写的设备名——有 Config Service `7a5a0000` + 身份覆盖特征 `7a5a0008` 判定为可写入开发板，仅有 Config Service 判定为旧固件，其余为只读参考设备；比对页新增三步流程条、角色徽章、「加入实时监控中的设备」与参考设备卡上的「复制为模板 → 写入开发板」。
- 验证：`tests/check_ble_monitor.py` 新增连接门 / 胶囊 / 串口作用域 / 路由 / 角色识别静态与 Node 运行时回归；Playwright 模拟设备 37 项通过（首次进站、连接后进入手册、胶囊六态与详情、断开重连、稍后连接、`#/flash` 不弹、已授权自动重连、深链返回、连接失败重试、模板写入回读、390px 移动端），页面 0 JS error。真机 Web Bluetooth 授权与自动重连仍需在 Chrome / Edge 中连接开发板确认。

### Pages 自动连接、多标签页关联、模板写入开发板与 GATT 中文解析（2026-10-30）
- 刷新自动连接：`tools/web/ble-monitor.html` 加载后通过 `navigator.bluetooth.getDevices()` 取回本站点已授权设备，按「上次连接的设备 → 其他已授权设备」排序尝试；支持 `watchAdvertisements()` 的浏览器先确认设备在附近再连接，单次连接带 15 秒超时。意外断线按 1.5/3/6/10/15/30 秒退避自动重连，手动「断开」不会重连；左栏新增「自动连接 · 断线重连 · 多标签页同步」开关、状态行与中文说明。
- 多标签页关联：同源标签页通过 `BroadcastChannel`（不可用时降级 `storage` 事件）互相发现；任一标签页连上设备后，其他标签页优先用同一授权自动建立自己的 GATT 连接，无法直连时进入「镜像」模式显示该标签页转发的实时功率 / 心率 / 踏频 / 速度，被镜像标签页关闭后自动尝试自行连接。
- 模板写入开发板：设备比对页「复制为模板」保存后直接打开写入面板，比对页新增模板列表；模板条目与实时监控设备卡均可「写入开发板」。可写字段：设备名（经配置事务写入）、厂商、型号、序列号、硬件版本、固件版本、软件版本；写入前二次确认，写入后回读确认已落盘 NVS 再刷新 DIS；支持「恢复内置值」。
- GATT 中文解析：服务列表为每个服务 / 特征附中文名称与用途说明，属性标签中文化（读 / 写 / 通知 / 指示）；可读特征连接时读取并解析，通知特征随推送实时刷新。已解析 CPS 功率 / 踏板平衡 / 曲柄与车轮转数、HRS 心率 / RR 间期 / 能量、CSC、RSC、FTMS 室内单车数据（速度 / 踏频 / 功率 / 阻力 / 能量 / 心率 / 时间等全字段）、跑步机数据、FTMS 状态 / 控制点响应 / 能力位 / 功率与阻力范围、传感器位置、外观、PnP ID、DIS 文本及 BikePower 配置服务各组。
- 修正 FTMS Feature UUID 为 `2ACC`（此前误标为 `2AD6`），`2AD6` 改为 Supported Resistance Level Range；`FTMS Indoor Bike Data` 解析改为严格按 flags 顺序跳过各可选字段。
- 固件：Config Service 新增 `7a5a0008` DIS 身份覆盖特征；DIS 增加序列号 `2A25`、硬件版本 `2A27`、软件版本 `2A28`，厂商 / 型号 / 版本读值改为「NVS 覆盖值优先，否则编译期内置值」。新增领域模块 `device_identity`（编解码、UTF-8 与控制字符校验）与 `device_identity_store`（独立 NVS namespace `bp_ident`），host 回调只投递 mailbox，主循环落盘成功后再生效。
- 验证：host 单测 `6144/0`（新增身份覆盖编解码、非法版本 / 字段数 / 截断 / 尾部多余 / 控制字符 / 截断 UTF-8 / 超长拒绝等用例）；`idf.py build` 通过，app 分区剩余 72%；`tests/check_ble_monitor.py` 新增自动连接 / 跨标签页 / 身份写入 / GATT 中文解析静态门禁与 Node 运行时回归（身份覆盖编解码往返、功率 260 W / 心率 145 bpm / FTMS 功率踏频 / 状态 / 功率范围解析）；Playwright 双标签页验证跨标签页发现与镜像、写入面板、GATT 中文列表渲染，页面 0 JS error。真机自动重连、DIS 覆盖写入与手机缓存刷新仍需连接开发板确认。

### Pages BLE 工具台三模块扩展（2026-10-28）
- `tools/web/ble-monitor.html`：顶部任务导航新增「通知检查器」「健康检查」「ERG 控制台」三个模块入口，与原有「实时监控／固件刷写／设备比对／用户手册」共用同一套深黑锈橙设计系统（Bodoni 字模、Menlo 工程 mono、方角 1px 边界）。
- BLE 原始通知检查器（`inspector`）：支持扫描连接任意广播骑行服务的 BLE 设备，或沿用「实时监控」已连接设备；枚举全部 Primary Service 与特征，为所有 `notify` / `indicate` 特征提供复选订阅；右侧滚动日志按毫秒时间戳 + 特征名 + 长度 + Hex 打印原始帧，对 CPS / HRS / CSC / RSC / FTMS Indoor Bike / FTMS Status / FTMS Control Point 自动追加解析摘要；最近 500 帧可按特征筛选、暂停滚动、导出 CSV。
- 一键健康检查与报告导出（`health`）：按浏览器环境、Web Bluetooth 可用性、GATT 连接、DIS 身份、服务与特征枚举、关键通知订阅、10 秒窗口频率/间隔统计、BikePower 配置服务可用性 8 个步骤顺序验证，每步独立 PASS / WARN / FAIL / SKIP；最终生成的 JSON 报告包含浏览器环境、脱敏后的设备身份（`device_id` 以每次运行生成的盐值 SHA-256 截断为前 32 位哈希）、完整 GATT 服务与特征结构、通知计数与首 5 条样本（仅元数据）、以及每步摘要，可直接导出或在页面内预览。
- FTMS ERG 控制面板（`erg`）：解析 FTMS Supported Power Range (0x2AD8) 自动夹紧目标功率范围，无该特征时退化为固件默认 `0 – 2000 W`；订阅 Control Point (0x2AD9) indication 与 Fitness Machine Status (0x2ADA) notification；提供 Request Control / Start / Resume / Stop / Pause / Reset / Set Target Power 控件，所有写入统一走全局二次确认弹窗（显示具体字节与十六进制 opcode）；监听 `gattserverdisconnected`，断链时立即清空 Control 授权状态并记录安全日志，防止误以为仍在控制设备；事件流以时间戳 + 类型 + 摘要 + 原始 Hex 滚动追加。
- 新模块共用的 Guarded 二次确认弹窗支持 ESC 取消、Enter 确认；在 `document.addEventListener` 不可用的测试运行时自动降级，不破坏现有内联 JS 回归。
- 新增 UUID 字典条目：FTMS Control Point `2ad9`、FTMS Feature `2ad6`、Supported Power Range `2ad8`、修正 `2ad1` 名称为 Supported Resistance Level Range。
- 验证：`tests/check_ble_monitor.py` 29 项全绿（含 Node 内联 JS `node --check` 与协议小端运行时回归）、`tests/test_prepare_web_flash_site.py` 7/7、`tests/check_portal_structure.py` 238 项全绿、`tests/check_portal_js.py` 通过；1280×900 与 390×900 下 Playwright 对三个新模式完整截图，页面控制台 0 error / 0 warn（除离线环境下 esp-web-tools CDN 预期超时）。未触发真实 Web Bluetooth 授权，真机 FTMS Control Point 写入、Supported Power Range 读取与 10 秒通知窗口统计仍需用户在浏览器中手动连接 BikePower 开发板确认。

## [4.2.0] - 2026-10-27

### 核心功能端到端验证与发布门禁
- `tests/ble_config_e2e.py`：新增 Config Service 真机 P0 测试，自动覆盖 Meta 与五组配置读取、stale revision、CANCEL、缺组、非法值失败不污染、五组合法修改、断开重连、NVS 重启持久化、广播掩码触发 GATT 重建；无论测试成功或失败都在 `finally` 恢复完整原配置并再次重启核对。
- `tests/test_ble_config_e2e.py`：新增无需设备的协议帧、五组变更、非法值和 GATT 掩码离线回归；接入 quick、full 和 `build_all.sh` 构建前门禁。
- `tests/device_profile_ble_harness.py`：无需进入 WiFi 配网，直接通过 Config Service 临时切换 cycling/running GATT profile，执行真实 BLE 自测后在 `finally` 恢复五组原配置；`operation_gate --device-profile` 因此可自动覆盖互斥的另一 profile。
- `tests/operation_gate.py`、`scripts/tools/device_acceptance.py`：把全量配置读写与 NVS 持久化加入 device 聚合流程和 P0 结构化证据，证据 schema 升级为 v2，旧版本/Git/证据结构不能复用；full 构建先用仓库内 `sdkconfig.defaults` 重新配置，自动修复历史临时 SDKCONFIG 路径造成的 CMake 缓存失效。
- 验证：`operation_gate.py --level quick` 全绿，host `6123/0`，配置 E2E 离线协议回归、BLE vectors、重连/profile/running harness、门户 mock/静态门禁和 Pages 生成器均通过；正式真机结果写入与固件版本、Git ID、板型绑定的 release 证据。

### Pages 全量 NVS 配置读取与修改（2026-10-27）
- `components/bikepower_domain/ble_config_codec.c/.h`、`config_store.c/.h`：新增显式小端二进制配置协议，按 Core、Profile、Running、LED、Identity 五组覆盖 `config_data_t` 的全部持久字段；完整配置应用先在引擎副本上校验，失败不污染正式运行态，并保留合法的 ERG 会话目标。
- `main/ble_bikepower.c/.h`、`bikepower_config.h`：新增始终注册的 BikePower Config Service（`7a5a0000-4c7a-4f2a-9b3e-6d1f4a8c0b21`）及 Meta、五个配置组、Control 共七个特征；写入采用 BEGIN → 分组写入 → COMMIT/CANCEL 事务和 revision 并发保护，NimBLE 回调只投递 mailbox，不直接写 Flash。
- `main/app_main.c`、`nvs_store.c`：主循环串行校验完整配置，在临时引擎上应用并成功提交 NVS 后才替换正式引擎；失败返回明确结果且保持旧配置。运动 Profile 或广播掩码变化会等待客户端断开后安全重建 GATT，设备名和 LED 配置同步刷新。
- `tools/web/ble-monitor.html`：连接后读取开发板全部持久配置，提供基础参数、身份与广播、骑行、跑步和五种 LED 场景的编辑表单；支持 UTF-8 字节长度与数值范围校验、可聚焦错误摘要、未保存状态、重新读取、恢复设备值、JSON 导出、保存进度及 NVS 成功/失败反馈。旧固件没有配置服务时降级为只读监控，不影响实时曲线。
- `tests/check_ble_monitor.py`、`test/test_domain.c`：增加配置 UUID、读写事务、revision、保存反馈、断连和 GATT 重建提示的静态门禁，以及五组全字段往返、小端字节序、长度/版本拒绝、失败不污染、控制响应和完整引擎应用回归。
- 验证：host 单测 `6123/0`，独立 `build-codex` ESP-IDF 完整构建通过（固件 `0x117740`），BLE 监控静态门禁、内联 JS 语法、网页刷写站点生成器 7/7、`git diff --check` 通过；配置表单与旧固件降级状态完成 1280×720 / 375×812 布局检查。未连接真实开发板执行 Web Bluetooth/NVS 写入，真机事务、重广播和断电恢复仍待验证。

### Pages 实时曲线会话历史与精确读数（2026-10-27）
- `tools/web/ble-monitor.html`：实时曲线由固定最近 30 秒改为默认保留并展示整次浏览器连接会话，提供 30 秒、2 分钟、10 分钟、全程四档窗口；X 轴按会话经过时间持续增长，通知停更或断连造成的时间空档不会被伪造为连续曲线。
- 曲线支持指针、触摸与键盘左右键逐点查看时间、功率、踏频、心率和速度；三条线使用不同颜色与线型，可独立显示或隐藏，并显示当前可见区间的最小值、平均值、最大值、时长和样本数。
- 增加暂停/继续图表跟随、完整会话 CSV 导出、显式清空历史和断连后保留曲线；JSON 监控报告同步包含会话起止时间、样本数和历史数据。
- 长会话在浏览器内最多保留 12 小时或 50000 个样本，SVG 绘制前按时间分段并做保留极值的降采样，避免长时间运行后节点和路径无限增长。
- `tests/check_ble_monitor.py`：新增历史保留、动态 X 轴、精确读数、键盘操作、暂停、系列开关、统计、长会话降采样、CSV 和断连保留门禁，并禁止恢复固定 30 秒硬裁剪。
- 验证：`tests/check_ble_monitor.py` 全绿（含内联 JS `node --check`），网页刷写站点生成器 7/7，`git diff --check` 通过；浏览器以 180 个合成样本验证全程/30 秒窗口、动态 X 轴、统计、指针与键盘读数、暂停状态，1280×720 和 375×812 均无横向溢出，控制台 0 error/warn。未触发真实 Web Bluetooth 授权，真机通知仍需用户在浏览器中手动连接确认。

### Pages 刷写引导与骑行设备过滤（2026-10-27）
- `tools/web/ble-monitor.html`：固件刷写页改为面向第一次使用者的三步流程，补充约 2 分钟耗时、数据线/串口识别、英文进度状态、Erase 数据提醒和找不到串口的排错说明。
- ESP Web Tools 安装中与未选择串口弹窗增加受控 Shadow DOM 主题兼容层，使用信号宣言的深黑、深棕、锈橙令牌和中文辅助说明；浏览器原生串口选择窗口继续保持系统外观。
- Web Bluetooth 首次授权由 `acceptAllDevices` 改为 CPS、HRS、CSC、FTMS 广播服务过滤，RSC 保持可选读取但不会让仅跑步设备进入骑行列表；已授权设备连接后再按实际 GATT 服务做二次复核。
- `tests/check_ble_monitor.py`：新增骑行服务过滤、RSC 排除、GATT 二次复核、ESP Web Tools 主题层和中文帮助门禁，并禁止以任意空白形式恢复 `acceptAllDevices: true`。
- 视觉验证：1440×900、375×812 均无横向溢出；真实 ESP Web Tools v10.4.0 Installing 弹窗主题注入通过，浏览器控制台 0 error/warn。
- 回归验证：`tests/check_ble_monitor.py` 全绿，网页刷写站点生成器 7/7，`git diff --check` 通过；`quality_gate.py` 99 PASS / 2 个预期 dirty-worktree WARN / 0 FAIL，包含 ESP-IDF build 与 host 6093/0。

### 真实骑行数据模型优化与稳定性收口（2026-10-27）
- `components/bikepower_domain/power_engine.c/.h`、`domain_config.h`：以 MyWhoosh FIT 中间 5-85 分钟的 4800 个对齐 1Hz 样本为基线，功率慢层使用 6-18 秒随机航点间的 smoothstep 连续过渡，叠加每秒更新的相关快层；快层跟随系数由 `0.65` 提高到 `0.70`，在不扩大 ±50W 总边界的前提下把秒差 P95 从 11W 提高到 12W；默认踏频浮动为 ±8rpm，踏频保持与功率的弱正相关，`snapshot_count` 使用 `uint64_t`。
- `components/bikepower_domain/hr_model.c/.h`：FTP 映射以 85% 阈值心率为锚点压缩到 70% 幅度，并增加 ±7bpm、30-90 秒连续独立游走；重置路径同步清理周期缓存、计数器和游走状态。
- `main/app_main.c`：BLE 初始化后以 `esp_random()` 播种领域 RNG，避免真机每次上电复现相同轨迹；host 测试仍显式固定种子，保证回归可复现。
- `main/web/app.js`、`tests/mock_server.py`：前端和 mock 的新配置默认值同步为功率 ±50W、踏频 ±8rpm。
- `components/bikepower_domain/config_store.c`、`domain_config.h`：配置 schema 升级为 v12；仅把 v11 中仍等于历史默认的 `power_float=5` 迁移为 FIT 拟合默认 `50`，其他用户自定义幅度和基础配置保持不变，v6-v10 继续逐级迁移。
- `tests/analyze_fit_reference.py`、`tests/fixtures/ride_reference_metrics.json`、`requirements-test.txt`：新增 FIT 指标提取与 SHA-256 固定基准，可复验均值、标准差、秒差、自相关、功率/踏频相关和功率→心率最佳滞后。
- `test/test_domain.c`：新增 16 种子 90 分钟统计回归、上下边界最大/零浮动、Road 单点区间、ERG 0/2000W 与一小时每秒换目标、心率极值锁定/解锁、2000 轮模式切换、24 小时等效快照，以及 1Hz 通知抖动、约 2% 丢样和约 3% 重复保持仿真；补充 v11 历史默认迁移、自定义值保留、旧版本逐级升级和 v12 幂等测试。
- 开源调研：参考 SmartSpin2k 的加速仿真、多种子/延迟/抖动/丢样与边界 workout 方法，以及 qdomyos-zwift fake bike 的虚拟设备思路；两者分别为 GPL-2.0/GPL-3.0，本项目只独立实现测试方法和统计模型，未复制其源码。
- 当前固定种子仿真：功率 `189.9±20.4W`、秒差 P50/P95=`4/12W`、AC1/AC5=`0.955/0.704`、功率/踏频相关 `0.276`；心率 `154.0±5.2bpm`，即时/滞后 30 秒相关 `0.153/0.351`。附件参考分别为 `190.7±20.7W`、`3/12W`、`0.955/0.708`、`0.296`、`152.4±5.2bpm` 和 `0.156/0.342`。
- 验证：FIT 固定基准复验通过；`make -C test clean && make -C test run` 为 6093/0；Clang `-Werror` + ASan/UBSan 6093/0（macOS LeakSanitizer 不支持，未启用 leak 检查）；`operation_gate.py --level full --build` 全绿（含 3 分钟核心流程 6 轮耐久与 ESP-IDF 编译）；`quality_gate.py` 99 PASS / 2 个预期 dirty-worktree WARN / 0 FAIL；`git diff --check` 通过。固件 `0x116410`（1,139,728 字节），factory app 分区剩余 2,923,504 字节（71.95%）。
- `main/bikepower_config.h`：generic-c3 真机反复连接发现 500ms 广播间隔会放大 macOS CoreBluetooth 建链延迟，5 分钟基线出现 3 次连接失败；将广播间隔缩短为 100ms 后，同机同脚本 90 秒 A/B 连续 7 轮、72 个 CPS 通知，扫描/连接/空通知均为 0 失败，单轮耗时由最高 47.6 秒降到约 13-18 秒。
- generic-c3 保留旧 NVS 完成正式固件烧录，板上配置由 `sv=11/pfloat=5` 正确升级为 `sv=12/pfloat=50`；90 秒 steady CPS 为 `226-303W`、`258.7±22.4W`、秒差 P95=`12W`，相比修复前 `258-265W`、标准差 `2.2W`、秒差 P95=`1W` 明显恢复真实浮动。ROM 启动检查、cycling 五服务/DIS/四路 1Hz 通知、FTMS 非法目标拒绝、250W ERG 收敛到 249W 与 Stop/Pause 恢复均通过；m5stamp-c3、running profile、WiFi/BLE 共存、标准客户端及物理按钮/LED 仍保持 `NOT_RUN`，不得由 generic-c3 结果代替。

## [4.1.3] - 2026-10-26

### Pages BLE 工具台：任意设备连接与多设备比对（2026-10-26）
- `tools/web/ble-monitor.html`：页面入口改为三模式选择器——刷机 / 连接蓝牙设备 / 多设备比对复制，连接后才展示具体数据。
- 连接模式使用 `acceptAllDevices:true` + 完整 `optionalServices` 列表，可连接任意骑行 BLE 设备（心率带、智能训练台、功率计、踏频器、BikePower 开发板）；读取 DIS 全部字段（制造商、型号、序列号、硬件/固件/软件版本），枚举 GATT 服务与特征列表，并订阅 CPS/HRS/CSC/FTMS/RSC 通知展示实时功率/心率/踏频/速度。
- 比对模式支持连接多台设备，并排展示 DIS 字段与 GATT 服务列表，相同项绿色高亮、差异项黄色高亮，单台设备可一键「复制为模板」。
- 模板管理基于 localStorage：保存为模板、单个/全部 JSON 导出、删除、清空；对比维度仅包含 DIS 字段与 GATT 服务列表，不解析 CPS/CSC/HRS/FTMS payload。
- 保留原有 `ANOMALY_LIMITS`、`recordAnomaly`/`checkAnomalies`、各 `parse*` 解析函数、`downloadReport` 与 `connectAuthorized`（`getDevices`），新增 `UUID16`/`CHAR16` 友好名称字典。
- 验证：`tests/check_ble_monitor.py` 全绿（`node --check` 通过）；`tests/test_prepare_web_flash_site.py` 7/7。

### 服务开关动态控制 BLE GATT 注册（2026-10-26）
- `main/ble_bikepower.c`：GATT 服务表改为按 `broadcast_mask` 动态构建（`build_active_gatt_svcs`），未启用的服务不再注册到 GATT；例如只开心率时蓝牙只暴露 HRS（+DIS），行为与心率带厂商一致。
- 服务映射：骑行 CPS↔POWER、CSC↔CADENCE、HRS↔HEARTRATE、FTMS↔POWER|CADENCE；跑步 RSC↔POWER|CADENCE、HRS↔HEARTRATE、FTMS↔POWER|CADENCE；DIS 始终注册。
- `ble_bikepower_start` 注册前重置全部特征值句柄，`notify_one_nolock`/`indicate_one` 增加 `handle==0` 守卫，未注册服务的通知自动跳过。
- `start_advertising` 广播包 16-bit UUID 列表改为按已注册服务动态拼装，避免声明 GATT 中不存在的服务。
- `main/wifi_portal.c`：`apply_json_fields` 返回值由「仅 sport 变化」扩展为「sport 或 broadcast_mask 变化」，保存配置时若服务开关变化同样置 `s_ble_restart_requested`，由主循环在无连接时 stop→start 重建 GATT 表。
- `main/app_main.c`：BLE 重启日志文案改为涵盖 profile 与服务开关两种触发原因。
- `tests/check_config_consistency.py`、`tests/check_portal_structure.py`：适配广播 UUID 动态拼装与重启文案变更。
- 验证：`idf.py build` 通过；`check_portal_structure.py` 238/0、`check_config_consistency.py` 269/0、`check_nvs_schema.py`、`check_tasks_wdt.py`、`check_board_desc.py` 全绿。host 单测与协议向量因环境无 clang/gcc 未运行（codec 未改动）。

### GitHub 单一交付链路与仓库治理（2026-10-22）
- `v4.1.1` 的 10 个正式附件已原样迁移到 GitHub Release；双板固件和总包的 SHA256、ZIP 完整性及历史 manifest 30 条记录均通过复核。历史总包仅包含 generic-c3 证据，未补写或冒充 m5stamp-c3 真机验收。
- `scripts/tools/prepare_web_flash_site.py` 与 `.github/workflows/deploy-web-tools.yml` 移除旧托管渠道、secret 和回退逻辑；Pages 只消费 GitHub Release，正式部署要求完整双板固件，`main` 的 CI 成功或 Release 发布后刷新。
- `scripts/tools/publish_github_release.py` 替代旧发布脚本，正式创建 Release 前强制校验当前 HEAD/tag/远端推送状态、10 个标准附件和双板 P0 真机证据，拒绝覆盖既有 Release。
- 新增 GitHub CI quick harness、Harness 报告 artifact、CODEOWNERS、Issue 表单、PR 模板、Dependabot、自动 Release Notes 与安全政策；工作流契约测试锁定最小权限、超时、CI→Pages 依赖和 GitHub-only 发布边界。
- `requirements-test.txt` 集中声明 `bleak` 与 `pyserial`，CI 在运行 quick harness 前显式安装，避免干净 runner 在 BLE 重连/running 回归的导入阶段失败。
- CI checkout 固定 `fetch-depth: 2`，提交卫生改为比较 `HEAD^..HEAD`，避免浅克隆环境下 `git show --check` 返回非零而误判已通过 Harness 的提交。
- `README.md`、`PROGRESS.md`、`docs/dev/`、`docs/wiki/`、`tests/README.md`、`.trae` 规则与记忆同步为 GitHub Release → Actions → Pages 唯一交付链路；真实双板浏览器刷写仍保持待人工验收。
- 验证：`python3 scripts/tools/quality_gate.py` 99 PASS / 0 WARN / 0 FAIL，包含 `idf.py build`、host 5892/0 和全部 GitHub/网页契约；GitHub CI `39788358395` 成功并上传 Harness 报告，随后自动触发 Pages `39788447410` 成功。线上首页 HTTP 200，`latest.json` 为 `provider=github`、`version=4.1.1`，双板固件下载 SHA256 与 `ESP32-C3` / `offset=0` manifest 均复核一致；真实浏览器连接开发板刷写仍为 `NOT_RUN`。

### 仓库托管阶段性迁移（2026-10-22，已由单一链路收口取代）
- 主仓库迁移至公开的 GitHub `MengEn-Ink/bikepower-c`，默认分支为 `main`；本地 `origin` 已切换到 GitHub，原 Gitee 远端改名为 `gitee` 保留。
- 已向 GitHub 上传 5 个本地分支和 14 个历史版本标签，并校验远端 `main` 与本地提交一致。
- 既有 `publish_gitee_release.py` 和 Gitee Release 证据链暂时保留为发布渠道；本次只迁移源码仓库管理，不把发布渠道迁移与仓库上传混为一项。

### BLE Monitor Pages 与网页固件刷写（2026-10-22）
- `tools/web/ble-monitor.html`：在原 BLE 数据监控页增加双板型固件刷写卡片，自动读取部署生成的最新版本、发布时间、文件名和 SHA256；集成 ESP Web Tools，通过 Web Serial 由用户选择串口后刷写 ESP32-C3 merged bin。
- `scripts/tools/prepare_web_flash_site.py`：优先获取 GitHub 最新 Release，必要时持 `GITEE_TOKEN` 回退 Gitee；严格选择当前 tag 的 generic-c3 / m5stamp-c3 固件及旁文件，校验 SHA256 后生成同源固件、`latest.json` 和两个 `offset=0` manifest。没有完整 Release 时继续生成 BLE Monitor，并把刷写状态标为不可用。
- Gitee 私有 Release 回退通过带鉴权的附件 API 下载，不再直接请求只适合浏览器会话的 `browser_download_url`；Actions secret 中的 token 不写入生成索引或下载地址。
- `.github/workflows/deploy-web-tools.yml`：新增 GitHub Pages 构建与部署，支持 main 相关改动、Release 发布、每日同步和手动触发；使用 Pages artifact 隔离远端下载地址。
- `tests/test_prepare_web_flash_site.py`、`tests/check_ble_monitor.py`、`tests/operation_gate.py`、`scripts/tools/quality_gate.py`：新增离线生成器回归、网页/Actions 静态契约和统一门禁接线；质量门禁通过 `idf_tools.py export --format=key-value` 激活自动探测到的 ESP-IDF 工具链。
- `README.md`、`docs/user/`、`docs/wiki/09-build-and-test.md`、`docs/dev/01-technical-reference.md`、`docs/dev/05-operation-test-gate.md`、`tests/README.md`、`PROGRESS.md`：同步 GitHub Pages 入口、浏览器安全边界、Gitee 回退配置、操作覆盖矩阵和双板真机待确认项。
- 验证：`python3 tests/operation_gate.py --level quick` 全绿（含 5892/0 host 断言、协议/running/profile/reconnect harness）；网页生成器 7 项回归与真实 Gitee v4.1.1 双板站点生成通过；`python3 scripts/tools/quality_gate.py` 通过（85 PASS / 2 个预期 dirty-worktree WARN / 0 FAIL，包含 `idf.py build`）。GitHub Pages 已上线，两个在线固件与 manifest 的 SHA256、芯片、偏移和文件路径已校验；generic-c3 / m5stamp-c3 浏览器真机刷写仍待确认。

### P0 协议、会话与可靠性修复（2026-10-22）
- `components/bikepower_domain/ble_payload_codec.c/.h`、`main/ble_bikepower.c`：新增生产纯 C BLE codec；CPS 改为标准 8B/flags `0x0020`，CSC 为 5B，FTMS Bike 按广播项输出 8B/6B/4B，Treadmill 改为 `0x0504`/10B，RSC 统一 10B、运行/暂停 flags `0x07/0x03`、距离 0.1m，RSC Feature 改为 2B `0x0007`。
- `components/bikepower_domain/running_engine.c/.h`、`power_engine.c/.h`、`main/app_state.c`：新增非持久化 running 会话；暂停时速度/步频/步幅归零且距离/用时冻结，Start 恢复累计，Reset 清累计并保持原运行/暂停态。running FTMS Start/Stop/Reset 只有在应用回调接纳后才返回 Success 和更新 Status，合法参数但回调缺失/拒绝返回 `Operation Failed (0x04)`；Fitness Machine Status 改用独立标准操作码 `Reset=0x01`、`Stopped/Paused=0x02`、`Started/Resumed=0x03` 和对应 1B payload。
- `components/bikepower_domain/power_engine.c`、`config_store.c/.h`、`main/nvs_store.c`：ERG 改为会话态，设定/清除目标不再覆盖 `base_power` 或制造持久化脏标记；禁止通用 mode setter 直接进入 ERG；`config_store_from_engine()` 统一持久化映射，旧 NVS ERG 值加载时规范化为 steady。
- `main/app_main.c`、`main/app_state.c`、`main/radio_ctrl.c`、`main/wifi_portal.c/.h`：WiFi done callback 改为可确认接纳，队列满时使用 pending latch 由主循环消费；退出配网继续经 `radio_ctrl` 幂等清理 HTTP/DNS/SoftAP，并保留原错误恢复态。
- `tests/ble_protocol.py`、`tests/fixtures/ble_protocol_vectors.json`、`test/ble_codec_cli.c`、`tests/test_ble_protocol_vectors.py`：新增无 bleak parser、10 组独立 golden vectors 和 C CLI，交叉验证生产 encoder 与测试解析器，拒绝旧 CPS/Treadmill 和字段长度不一致的数据包。
- `tests/stage3_conn_test.py`、`tests/test_ble_reconnect_harness.py`：重连门禁升级为两轮独立扫描、连接和显式断开，第二轮禁止复用第一次扫描结果且必须命中与首轮相同的设备 identifier。
- `tests/test_ble_running_harness.py`：新增 running 离线回归，验证控制点按 opcode 等待 indication、增长/冻结 helper 的严格多样本语义，以及 moving/pause/reset/resume 四阶段结构；已接入 quick、quality gate 和双平台构建前门禁。
- `tests/device_profile_harness.py`、`tests/test_device_profile_harness.py`、`tests/operation_gate.py`：新增 profile-aware 真机编排；配网态分别切换 cycling/running，测试阶段强制 `broadcast_mask=7`，结束后在 `finally` 恢复原 profile/mask 及全部 running 持久配置；running `--control` 逐 opcode 等待 indication，并按 moving → Stop 冻结 → paused Reset 清零保持暂停 → Resume 恢复四阶段采集多样本；无配网态必须声明单一当前 profile，另一 profile 保持 `NOT_RUN`。
- `tests/check_ftms_control_contract.py`、`tests/check_wifi_done_contract.py`、`tests/check_ble_broadcast_monitor.py`：新增控制点接纳/标准 Status、WiFi 完成可靠性和广播测试配置恢复失败阻断契约；Windows 无 host C 工具链或 `-SkipHostTest` 时 golden vectors 显式降级为 `--parser-only`，不再误调用 `make`。
- 验证：`python3 scripts/tools/quality_gate.py` 通过（81 PASS / 2 个预期 dirty-worktree WARN / 0 FAIL，包含 `idf.py build` 与 5892/0 host 断言）；完整 BLE vectors 3 项通过（覆盖 10 组 vectors），隐藏 `make` 的 `--parser-only` 为 2 项通过/1 项按预期跳过；配置一致性 269/0，quick operation gate 与全部协议/harness/可靠性契约通过。
- 环境限制：当前 macOS 环境无 `pwsh`/`powershell`，`scripts/build_all.ps1` 未做 PowerShell 实机执行；已完成 parser-only 行为测试与脚本结构审查。
- 未执行：本轮改动尚未在 generic-c3/m5stamp-c3 上重新烧录；cycling、running `--control`、双次重连、广播开关、配网退出、标准客户端和物理按钮/LED 均保持 `NOT_RUN`，不得沿用历史 release 证据冒充通过。

### 项目复审、源码卫生与文档治理
- `main/bikepower_config.h`、`main/captive_portal.c`、`main/radio_ctrl.c`、`main/wifi_portal.c`：集中 DNS/HTTP 任务栈、报文、TTL、网关地址、socket 上限和停止等待参数，移除平台实现中的散落魔法数；设备行为保持不变。
- `main/app_main.c`、`main/app_state.c/.h`、`main/ble_bikepower.c`：移除未使用 include，清理“阶段5接入”等过期注释；此前审查阶段曾如实标记旧 9 字节 CPS 布局，本轮已由标准 8 字节 codec 取代。
- `docs/dev/12-top5-protocol-stability-design.md`、`docs/dev/13-project-review-and-optimization.md`：恢复规范目录，记录 P0 协议/状态可靠性修复设计和本轮分级优化清单。
- `docs/INDEX.md`、`docs/wiki/`、`.trae/rules/`、`.trae/memory/`、`PROGRESS.md`：建立文档权威顺序，修复本机绝对链接、版本、路由数、FTMS OpCode、广播间隔、设备名预算和发布状态漂移。
- `tests/check_config_consistency.py`、`scripts/tools/quality_gate.py`：把规范目录、可移植链接、当前版本、路由计数和新增治理文档纳入静态门禁。
- 验证：`python3 scripts/tools/quality_gate.py` 通过（63 pass / 2 个预期 dirty-worktree warning / 0 fail，含 `idf.py build` 与 5841 条 host 断言）；`python3 tests/operation_gate.py --level quick` 通过；`python3 -m unittest tests/test_serial_daemon.py tests/test_serial_boot_check.py` 3 项通过；`git diff --check` 通过。

### 真机测试修复（v4.1.1 发布后）
- `tests/serial_capture.py`：`--check-boot` 的 coredump 致命标志原用裸词大小写不敏感子串匹配，会命中分区表标签行 `3 coredump Unknown data`，导致任何正常启动都误报致命异常。改为逐行扫描并跳过 `boot:`/`esp_image:` 分区表行，致命词收敛为真实崩溃日志短语（`Saving core dump`/`Coredump to`/`espcoredump`）。
- `tests/ble_selftest.py`：`parse_cps` 原用 `<HH`（2 字节 flags）解析，与固件实际 1 字节 flags + 有符号 int16 功率的 CPS 包错位，造成功率读数为垃圾值（2561/7680W）、ERG 收敛误判失败。改为 `flags=data[0]` + 有符号 `<h` 功率，与 `parse_rsc` 对齐。
- `tests/test_serial_boot_check.py`：新增“分区表 coredump 标签不误报”“真实 coredump 触发误报”两条回归用例。

### v4.1.1 通用版真机验收（generic-c3，串口 /dev/cu.usbmodem101，固件 ga9f127c）
- 编译前门禁：host 单测 5841 通过、mock 门户保存通过、3 分钟核心流程耐久 6 循环通过。
- 启动：`serial_capture.py --check-boot` 通过，ROM 复位启动标志完整，无 panic/WDT/Backtrace/真实 coredump。
- BLE：`ble_selftest.py` 全绿——CPS/HRS/CSC/FTMS/DIS 五服务齐全、DIS 版本正确、FTMS Feature 正确、ERG 收敛（基线 198W→目标 200W→实测 202W→Stop 200W）、非法目标正确拒绝。
- 连接：`stage3_conn_test.py` 连接/断开与自动重广播通过。
- 证据：`tests/reports/device-acceptance-generic-c3.json`（P0 PASS 3 / NOT_RUN 9），已随 release 总包 `evidence/` 分发。
- 待验证：m5stamp-c3 真机、物理按钮/LED、手机 Captive Portal 弹窗、配网门户 HTTP、72h 老化。

## [4.1.2] - 2026-10-24

### 协议修复
- CPS Measurement 改为规范的 8 字节 crank-only 帧（2 字节 flags + 功率 + 曲柄转数 + 曲柄时间），修复 v4.1.1 发布固件用 1 字节 flags 导致标准客户端（码表/Zwift）功率解析错位的问题。

### 验收门禁调整
- `scripts/tools/device_acceptance.py`：新增 P0 自动项 `soak_5min`（5 分钟设备耐久），移除 `aging_72h` 阻塞项；跑步 profile、配网门户、广播项因需切换测试机网络降为 P1；实体按钮、WiFi 二次确认、LED、手机 Captive Portal、配网退出同为 P1，允许 `NOT_RUN` 且不阻塞发版。
- 新增 `tests/device_soak_5min.py`：反复扫描/连接/订阅/断开 5 分钟，检查连接失败与通知断流。
- `tests/operation_gate.py` device 模式接入 5 分钟设备耐久。

### 单板发布支持
- `scripts/tools/check_release_artifacts.py`：新增 `--boards`，按参与发布板型计算附件与证据要求。
- `scripts/tools/publish_github_release.py`：新增 `--boards`，默认单板 `generic-c3`，Release 说明按板型生成。
- `scripts/tools/prepare_web_flash_site.py`：允许 Release 只包含单个受支持板型；完全没有固件时才判定不可刷写。
- `tests/test_prepare_web_flash_site.py`：改为单板可选、无板型报错。

### 工具与文档
- `scripts/idf_common.psm1`、`scripts/dev.ps1`、`.gitignore`、`docs/dev/08-windows-build-guide.md`：ccache 缓存目录重定向到项目内，补充 Windows 实测耗时与 `stats` 命令。
- `README.md`、`PROGRESS.md`、`docs/dev/05-operation-test-gate.md`、`docs/dev/10-stable-delivery-design.md`、`docs/dev/03-test-coverage-analysis.md`、`.trae` 规则与记忆同步新的验收口径与单板发布能力。

### 验证
- `idf.py build`（ESP-IDF v5.5.1，generic-c3）通过；host 单测 5892 通过 / 0 失败。
- 真机 COM199：5 服务、DIS、FTMS、CPS/HR/CSC/FTMS 通知、ERG 收敛 201W、双次重连全部通过。
- Pages/Release/SHA256 三方一致；线上站点 HTTP 200 且包含 ESP Web Tools 刷写组件。

## [4.1.1] - 2026-08-11

### 收口修复
- `components/bikepower_domain/`、`main/nvs_store.c`、`main/wifi_portal.c`、`main/ble_bikepower.c`、`main/web/`：彻底移除跑步坡度字段、NVS key、Portal API/UI、FTMS Set Target Inclination 控制点和 Treadmill Data 坡度输出，配置 schema 升级到 v11。
- `tests/check_config_consistency.py`、`tests/check_portal_structure.py`、`test/test_domain.c`、`tests/test_portal_config_save.py`、`tests/ble_selftest.py`：新增/同步坡度残留门禁和跑步核心链路测试，BLE 自测改为验证速度、距离、心率、用时和目标速度控制。

### 稳定交付证据链
- `scripts/tools/device_acceptance.py`、`tests/test_device_acceptance.py`：新增绑定固件版本、Git ID 和板型的真机验收证据工具，支持初始化、单项更新、摘要与 P0 严格校验，写文件采用原子替换。
- `tests/operation_gate.py`、`tests/test_operation_gate_evidence.py`：device 门禁可将串口、骑行/跑步 BLE、重连、配网门户和广播开关结果自动写入证据文件，失败如实记录为 `FAIL`，未执行项保持 `NOT_RUN`，不覆盖人工按钮/LED 记录。
- `tests/serial_capture.py`、`tests/test_serial_boot_check.py`：新增 `--check-boot` 严格启动判定，空日志、缺少 ROM/复位标志或出现 panic、Task WDT、Backtrace、coredump 时返回失败；BLE 就绪由 `ble_selftest.py` 独立验证，兼容 release 固件 WARN 日志级别。
- `scripts/build_all.sh`、`scripts/build_all.ps1`、`scripts/tools/generate_release_docs.py`：Unix/Windows 构建在当前版本证据存在时按板型收录到 `evidence/device-acceptance-<板型>.json`，同步进入 manifest、测试报告和 release 总包；无设备环境仍允许本地构建。
- `scripts/tools/check_release_artifacts.py`、`scripts/tools/publish_gitee_release.py`：新增 `--require-device-evidence`，正式双板 Gitee 发布强制要求 generic-c3 与 m5stamp-c3 各自匹配当前版本/Git 且全部 P0 项通过，保持 10 个顶层上传附件不变。
- `tests/test_release_artifacts.py`、`tests/check_release_gate.py`、`scripts/tools/quality_gate.py`：新增证据缺失、Git ID 不匹配、P0 未完成和发布接线防回归测试。
- `scripts/tools/quality_gate.py`、`tests/check_config_consistency.py`：新增工作区/暂存区 whitespace 门禁，工作区 clean 时同步检查最近提交，防止 Markdown 行尾空格进入提交。

### 开发者文档
- `docs/wiki/`：新增 11 篇结构化 Code Wiki，覆盖架构概览、应用层模块、领域层、核心数据结构、状态机与事件、运行时流程、BLE 服务、WiFi 门户、构建测试、硬件约束等完整代码参考。
- `docs/dev/10-stable-delivery-design.md`、`docs/dev/11-stable-delivery-plan.md`、`docs/dev/05-operation-test-gate.md`：记录稳定交付设计、分批计划、人工结果录入和正式发布命令。
- `docs/archive/`：归档历史跑步升级计划和项目优化计划，移除游离 `docs/superpowers` 工作目录。

### 验证
- `python3 tests/test_device_acceptance.py`：通过，覆盖证据模型、严格模式、非法输入、原子读写和 CLI。
- `python3 tests/test_operation_gate_evidence.py`：通过，覆盖自动结果映射、新建证据和人工记录保留。
- `python3 tests/test_release_artifacts.py`、`python3 tests/check_release_gate.py`：通过，覆盖标准 release、完整证据、缺证据、过期证据、P0 未完成和 zip 篡改。
- `python3 tests/operation_gate.py --level quick`：通过，host 5841 断言、Mock 保存、操作矩阵、BLE 监控、门户结构和 JS 全绿。
- `make -C test clean && make -C test && ./test/test_domain`：通过，5841 断言 0 失败。
- `python3 scripts/tools/quality_gate.py`：通过，62 pass / 0 warn / 0 fail（门户渲染截图因沙箱限制跳过，非代码问题）。
- 真机烧录、按钮/LED 人工确认、手机 Captive Portal 多系统弹窗和 72h 老化尚未执行，证据保持 `NOT_RUN`，需人工确认后更新。

## [4.1.0] - 2026-07-11

### Windows 开发环境适配
- `scripts/idf_common.psm1`：新增 Windows PowerShell 共享模块，统一封装 ESP-IDF 路径探测、Python 环境探测、子进程调用、串口探测等通用逻辑。
- `scripts/dev.ps1`：新增 Windows 统一开发入口，支持 build/flash/monitor/test/check/clean/reconfigure/erase 子命令。
- `scripts/build_all.ps1`、`scripts/flash_latest.ps1`：重构使用共享模块，删除重复函数，统一走 IDF Python 环境。
- `scripts/tools/device_monitor.py`、`tests/stage3_conn_test.py`、`tests/serial_capture.py`：串口探测跨平台适配，支持 Windows COM 口。
- `tests/check_release_gate.py`：python3 调用改为 sys.executable（Windows 兼容）。

### 项目优化
- `sdkconfig.defaults`：显式启用 `CONFIG_ESP_COEX_SW_COEXIST_ENABLE`，让 WiFi/BLE 共存配网承诺有构建配置兜底。
- `main/bikepower_config.h`：低内存告警线从 40KB 提升到 80KB，保留 20KB 严重告警；新增 HTTP 请求体读取超时重试、BLE 锁有限等待常量。
- `main/radio_ctrl.c/.h`、`main/wifi_portal.c`：收窄 radio_ctrl 公共接口，SoftAP 启停 helper 私有化；`recv_body()` 对超时做有限重试；BLE 停止/扫描锁改为有限等待避免死锁。
- `scripts/tools/quality_gate.py`：修复 host 单测路径，避免重复执行 `make -C test` 导致误判。

### 跑步模式升级
- `components/bikepower_domain/running_engine.c`：完整升级跑步模式引擎，支持配速/配速浮动/步频/步频浮动/心率核心闭环，移除坡度配置。
- `components/bikepower_domain/config_store.c`、`include/config_store.h`：新增跑步模式配置字段（配速、配速浮动、步频、步频浮动），移除坡度字段。
- `components/bikepower_domain/include/domain_config.h`：跑步模式参数范围与默认值更新。
- `main/wifi_portal.c`、`main/web/`：网页端跑步模式首页精简为配速/步频/心率核心控件，移除坡度 UI。
- `main/web/app.css`：压缩跑步模式手机端高度，390×844 视口内可见可操作。
- `docs/archive/08-running-mode-full-upgrade-plan.md`、`docs/archive/09-running-mode-implementation-plan.md`：跑步升级方案与实施计划文档，当前已归档为历史计划。

### 外部运动设备分析
- `main/ble_scanner.c/.h`：新增 BLE 扫描器模块，支持限时扫描周边运动设备并收集广播数据。
- `components/bikepower_domain/device_analysis.c/.h`：新增设备分析领域层，按服务类型（CPS/CSC/HRS/FTMS）分类解析广播数据，过滤仅 DIS/BAS 的设备。
- `main/ble_bikepower.c/.h`：增加 central/observer 受控能力，配网页触发限时扫描，分析结果通过 `/api/scan-results` 和 `/api/device-detail` 输出。
- `main/web/app.js`、`main/web/index.html`：新增设备分析卡片，按设备类型（功率计/速度踏频/心率带/骑行台）大字展示核心数据，支持查看详细与原始广播数据。
- `main/device_template_store.c`：分析结果数值放大展示（功率/踏频/心率等），便于阅读。
- `main/app_events.h`、`main/app_main.c`、`main/app_state.c`：新增扫描事件和处理流程。
- `feat(ble)`：优化 Zwift 与 MyWhoosh 兼容发现，确保骑行 App 能稳定发现设备。

### 稳定性修复
- `fix(stack)`：修复 HTTPD 任务栈溢出导致设备崩溃，HTTP 服务器栈大小增加至 12288 字节。
- `fix(ble)`：修复外部设备数据读取失败问题，GATT 读取回调正确处理偏移和长度。
- `fix(ble)`：修正 CPS 功率解析偏移，功率值与规范一致。
- `fix(log)`：修复按钮日志刷屏和 Captive Portal 自动弹窗失败。
- `fix(config)`：增加 HTTP 服务器栈大小至 12288 字节，防止高并发请求时栈溢出。
- `main/radio_ctrl.c`：配网流程增加诊断日志，便于排查启动失败。

### 配置持久化
- `main/nvs_store.c`：新增跑步模式配置字段 NVS 读写，与领域层 schema 一致。

### 测试与门禁
- `tests/ble_selftest.py`：新增 RSC 跑步服务自测、外部设备扫描验证和 DIS 字段校验。
- `tests/check_config_consistency.py`：新增跑步模式配置一致性检查和外部设备分析字段校验。
- `tests/check_portal_structure.py`：新增设备分析卡片、跑步模式精简和广播项显隐静态回归检查。
- `tests/check_ble_advertising_fields.py`：新增 BLE 广播字段门禁。
- `tests/mock_server.py`：新增 `/api/scan-results`、`/api/device-detail` 和跑步模式配置路由。
- `tests/test_portal_config_save.py`：新增跑步模式配置保存测试。
- `tests/test_core_flow_endurance.py`：新增跑步模式核心流程耐久测试。
- `test/test_domain.c`：新增跑步引擎、设备分析和配置 schema 单测。
- `scripts/tools/quality_gate.py`：接入新增门禁脚本。

### 文档
- `docs/dev/01-technical-reference.md`：同步跑步模式升级和外部设备分析章节。
- `docs/dev/03-test-coverage-analysis.md`：更新测试覆盖口径。
- `docs/user/02-user-manual.md`：同步跑步模式操作说明和设备分析功能。
- `docs/INDEX.md`：索引新增文档。

## [4.0.6] - 2026-07-10

### 网页端升级说明
- `main/web/`：设置页“关于”模块去掉顶部介绍和能力概览，改为一页内紧凑展示当前版本、编译时间、在线升级入口和使用提醒。
- `main/web/`：新增 `https://easyhey.com/?firmware=MOD220` 在线升级地址及一键复制按钮；文案明确“仅支持电脑端烧录，手机端不支持升级”。
- `tests/check_portal_structure.py`、`tests/check_portal_render.py`、`tests/check_portal_render_gate.py`：新增关于页升级入口、电脑端限制、一键复制、旧介绍区移除和真实浏览器渲染截图门禁。

### 发布与烧录门禁
- `scripts/tools/check_release_artifacts.py`：新增 release 产物门禁，校验 10 个上传附件、SHA256 旁文件、`manifest.txt`、release zip 内容和 Git ID。
- `scripts/build_all.sh`、`scripts/tools/publish_gitee_release.py`：双板型 release 构建后自动执行本地产物门禁；Gitee 上传前复用同一门禁并要求源码已推送。
- `tests/check_release_gate.py`、`tests/test_release_artifacts.py`：新增 release 门禁接线检查和无需真实固件的功能样例，覆盖标准产物、SHA256 篡改和 zip 缺文件。
- `scripts/tools/quality_gate.py`、`tests/operation_gate.py`、`docs/dev/05-operation-test-gate.md`：聚合 release 产物门禁、门户渲染门禁，并在 full 操作门禁和操作矩阵中记录 `OP-REL-001`。
- `scripts/flash_latest.sh`、`tests/check_config_consistency.py`：烧录脚本在 build 前执行 `idf.py reconfigure`，刷新 `BIKEPOWER_GIT_SHA` / `BIKEPOWER_BUILD_TIME`；静态一致性检查防止该步骤被删回。
- `scripts/flash_latest.sh`：烧录前清理 `build/CMakeCache.txt` 中残留的 `sdkconfig.board.tmp`，避免先跑 `scripts/build_all.sh` 后临时板型配置被删除导致 reconfigure 失败。

### 文档事实防漂移
- `PROGRESS.md`、`docs/dev/03-test-coverage-analysis.md`、`docs/dev/04-running-mode-compatibility.md`：同步当前 `main/web/` 前端三件套、电脑端网页烧录、跑步模式实现状态和 v4.0.6 测试覆盖口径。
- `README.md`、`docs/dev/01-technical-reference.md`、`tests/README.md`：补充 release 产物门禁、门户渲染截图检查和 `flash_latest.sh` 构建前 reconfigure 说明。

### 验证
- `python3 scripts/tools/quality_gate.py`：通过，49 pass / 1 warn / 0 fail；唯一 warn 为当前工作区存在未提交改动。
- `python3 tests/operation_gate.py --level full --report /tmp/bikepower_operation_full_release_gate.md`：通过，覆盖 release 门禁接线、release 功能样例和 6 轮核心流程耐久。
- `./scripts/flash_latest.sh --port /dev/cu.usbmodem1101 --capture-seconds 20`：编译并烧录通过；启动日志 `tests/logs/flash_latest_20260710_132921.log` 显示 `generic-c3-v4.0.4-stable4.0.0-fix4.0.4-g1cbf634`、BLE 就绪、20 秒遥测正常。
- `python3 tests/ble_selftest.py 8`：通过，五服务齐全，DIS 固件名、CPS/HRS/CSC/FTMS 通知、FTMS 控制点、ERG 200W 收敛和 Stop/Pause 均正常。
- `python3 tests/stage3_conn_test.py --port /dev/cu.usbmodem1101`：通过，串口观察到 connected=1 / connected=0 状态机事件。

### 跑步模式精简
- `components/bikepower_domain/`、`main/wifi_portal.c`、`main/web/`、`tests/`：移除当前跑步模式的坡度配置、持久化和网页控件，保留配速、配速浮动、步频、步频浮动和心率作为核心跑步闭环。

### 用户手册
- `docs/images/web-ui/`、`docs/user/02-user-manual.md`：重新截取当前网页端操作页面，补充跑步首页和关于页截图，并将手册路径口径同步为“设置 → 配置设备”。

### 测试门禁
- `tools/web/ble-monitor.html`、`scripts/tools/serve_ble_monitor.py`、`tests/check_ble_monitor.py`：新增本地浏览器 BLE 监控客户端，支持连接已授权设备后持续观察 CPS/HRS/CSC/FTMS/RSC/DIS 数据、记录断连/通知停更/数值异常并导出报告；接入 `quality_gate.py`、`operation_gate.py` 和操作覆盖矩阵。
- `tests/ble_broadcast_monitor.py`、`tests/check_ble_broadcast_monitor.py`：新增真机广播项数据面门禁，通过配网页 `/api/config` 切换 `broadcast_mask`，验证功率/踏频/心率开关是否真实影响 CPS/HRS/CSC/FTMS 通知。

## [4.0.4] - 2026-07-07

### 网页加载与设置页重构
- `scripts/inline_static.py`、`main/CMakeLists.txt`：构建期对门户 HTML/CSS/JS 做轻量压缩并输出压缩报告，源文件保持可读，降低 Captive Portal 首包体积。
- `main/web/`：底部菜单栏固定高度并为每个页面设置稳定最小高度，避免多页面切换时底部导航因内容高度变化跳动。
- `main/web/`：设置页第二 Tab 从“设备信息”改为“配置设备”，只保留 BLE 广播名称修改、已复制设备信息和设备模板/物理按钮/LED 扩展设置入口。
- `main/web/`：关于页改为 A+ 精简布局，只展示能力概览、板型、固件版本和编译时间，去掉 Git 参数与设备名称重复信息，压缩为手机一屏优先展示。
- `main/wifi_portal.c`、`tests/mock_server.py`：`/api/state` 新增 `build_time`，网页关于页展示本次固件编译时间。
- `tests/check_portal_structure.py`：新增加载优化、底部导航稳定、配置设备/关于拆分和编译时间展示的静态回归检查。

## [4.0.3] - 2026-07-07

### 跑步模式与广播控制
- `components/bikepower_domain/`、`main/ble_bikepower.c`、`main/wifi_portal.c`、`main/web/`：新增跑步模式配置，提供 RSC 跑步速度/步频广播、跑步配速输入、配速浮动、步频浮动、坡度和跑步心率设置，适配 Zwift/MyWhoosh 等跑步客户端的跑步传感器发现路径。
- `main/web/`：首页顶部新增功率/配速、踏频/步频、心率广播项开关，默认全开；取消某项后隐藏对应窗口，并同步到固件广播 mask。
- `components/bikepower_domain/power_engine.c`、`main/app_state.c`：开发板按钮根据当前广播项选择可操作数值；只剩心率时按钮直接调心率。
- `main/web/app.js`：只剩心率广播时隐藏“联动/锁死”选项，并按固定心率保存，避免网页或按钮操作被心率联动状态影响；跑步只剩心率时隐藏坡度等无关窗口。
- `main/web/app.css`、`main/web/index.html`：压缩跑步模式手机端高度，底部保存按钮区改为 sticky，390×844 手机视口内可见可点。

### BLE 与设备行为修复
- `main/wifi_portal.c`、`main/app_main.c`、`main/radio_ctrl.c`：普通保存允许切换骑行/跑步，未连接时自动重启 BLE 以重建 GATT 服务表；已连接时等待断开后再重建，避免强制踢掉客户端。
- `main/app_state.c`、`components/bikepower_domain/power_engine.c`：ERG 训练退出或客户端不再下发 ERG 时恢复手动调功，避免功率停留在训练退出时的 ERG 目标值。
- `main/led.c`、`main/board_detect.c`：通用板 LED 低电平点亮策略修正，避免默认待连接状态表现为异常长亮。

### 网页端布局与测试门禁
- `main/web/`：骑行固定功率与配速机器人入口合并为高密度胶囊选择布局，自定义机器人功率范围合并为紧凑窗口，踏频和心率保持独立卡片。
- `tests/check_operation_coverage.py`、`tests/operation_gate.py`、`tests/check_portal_structure.py`、`tests/test_portal_config_save.py`、`test/test_domain.c`：新增操作覆盖门禁、广播项显隐、跑步配速/步频浮动、只剩心率直接控制、BLE 跑步 profile 切换和按钮目标选择等回归检查。
- 验证：`make -C test` 5524 通过 0 失败；`python3 tests/check_portal_js.py` 通过；`python3 tests/check_portal_structure.py` 179 通过 0 失败；`python3 tests/test_portal_config_save.py` 通过；`python3 tests/operation_gate.py --level quick` 通过；`python3 tests/operation_gate.py --level full --build` 通过；`python3 scripts/tools/quality_gate.py` 通过；`python3 tests/ble_selftest.py` 骑行模式通过；`python3 tests/ble_selftest.py --profile running 8` 跑步模式通过。

### 一致性修复
- `PROGRESS.md`、`docs/dev/01-technical-reference.md`、`docs/user/01-quickstart.md`：同步当前固件版本、配置 schema 版本、发版 tag 和热点名口径，修复 `check_config_consistency.py` 中版本与 `CONFIG_VERSION` 漂移导致的门禁失败。
- `sdkconfig.defaults`、`sdkconfig`：发版默认日志级别从 INFO 调整为 WARN，与项目发版规则和进度文档一致。

### 用户手册与发行版说明
- `README.md`、`docs/user/01-quickstart.md`、`docs/user/02-user-manual.md`、`docs/images/web-flash-serial-port.jpg`：普通用户烧录/升级固件统一改为网页端在线烧录，入口为 `https://easyhey.com/?firmware=MOD220`；README 和手册加入浏览器串口选择截图，弱化 Flash Download Tool、esptool 和 ESP-IDF 命令行路径，避免小白用户在多种烧录方式之间选择。
- `scripts/tools/publish_gitee_release.py`：Gitee Release 自动生成的“烧录说明”同步改为优先使用网页端在线烧录；命令行单文件烧录仅保留为开发者兜底方式。

### 测试流程
- `tests/test_core_flow_endurance.py`、`scripts/build_all.sh`、`tests/README.md`、`docs/dev/`、`.trae/rules/workflows/test-coverage.md`、`.trae/skills/real-device-test/SKILL.md`：核心流程耐久测试默认时长从 10 分钟压缩到 3 分钟，release 构建门禁同步使用 3 分钟默认值；如需长时间老化仍可通过 `--minutes` 或 `CORE_FLOW_MINUTES` 手动加长。

## [4.0.2] - 2026-07-06

### 固件产物测试报告与用户手册
- `scripts/build_all.sh`：分发固件生成流程改为“构建前门禁 → 双板型合并固件 → SHA256/manifest → 测试报告 → 用户手册 → release 总包”，`build/release/` 必须同时包含 generic-c3 与 m5stamp-c3 merged bin、`.sha256`、`manifest.txt`、`test-report.md`、`core-flow-endurance.md`、`user-manual.md`、`images/` 和 `bikepower-c-release-v<版本>-stable-fix-g<GitID>.zip`。
- `scripts/build_all.sh`、`scripts/tools/publish_gitee_release.py`、`docs/user/01-quickstart.md`：merged bin 生成与单文件烧录命令的 `flash_size` 从 `2MB` 修正为 `4MB`，与当前 `partitions.csv` 的 4MB single factory 布局一致，避免 bootloader 因 flash header 与分区表不一致而反复复位。
- `scripts/tools/generate_release_docs.py`：新增 release 随附文档生成脚本，从固件版本、Git ID、release 产物和 `docs/user/` 生成 `test-report.md` 与 `user-manual.md`。
- `scripts/tools/publish_gitee_release.py`：新增 Gitee Release 发布脚本，从 `.env` 读取 `GITEE_TOKEN`，支持 `--dry-run` 检查 tag、目标提交和待上传附件，正式发布时创建 Release 并上传总包、双板型固件、校验文件和随附文档。
- `docs/user/02-user-manual.md`、`docs/images/web-ui/`：用户手册改为侧重使用说明和操作步骤，新增当前网页端首页、用户资料、设备信息、物理按钮、LED 指示、LED 静默模式、设备模板截图；release 手册会同步携带 `images/` 图片目录，避免离线分发断图。
- `.trae/rules/workflows/device-testing.md`、`.trae/rules/workflows/test-coverage.md`、`.trae/skills/real-device-test/SKILL.md`、`.trae/skills/release/SKILL.md`、`.trae/memory/project-context.md`：固化“每次生成可分发固件必须同步测试验证并输出报告/用户手册”的规则；未执行的真机或人工项必须写明原因，不能默认为通过。
- `README.md`、`docs/dev/01-technical-reference.md`、`docs/dev/03-test-coverage-analysis.md`、`docs/INDEX.md`、`tests/README.md`：同步标准 release 产物、测试报告、用户手册和总包生成说明。
- `scripts/tools/quality_gate.py`：新增 release 文档生成脚本、Gitee Release 发布脚本和 mock 配网页保存测试为必备资产检查项。

### 测试用例体系
- `test/test_domain.c`：新增场景级 host 单测，覆盖模拟按钮短按/长按重复调功后功率、踏频、心率输出；随机功率变化下心率随动趋势；固定模式功率/踏频/心率浮动启停效果；网页端保存配置后的序列化、反序列化与引擎恢复链路。
- `tests/test_portal_config_save.py`：新增无需真机的 mock HTTP 测试，自动启动 `tests/mock_server.py`，模拟网页端 POST `/api/config` 后读取 `/api/state`，验证功率、踏频、心率锁定、浮动幅度、按钮步进、用户资料、自定义配速档和 LED 配置即时回显。
- `tests/test_core_flow_endurance.py`：新增默认 10 分钟核心流程耐久测试，循环模拟按钮短按/长按调功、功率变化心率随动、网页端首页和设置页编辑、LED 静默模式、设备模板扫描/读取/保存/应用/删除、配网续期与关闭 WiFi，并输出 markdown 明细报告。
- `tests/test_runner.sh`、`tests/README.md`：新增 `-m` mock 配网页保存测试入口、`-e` 核心流程耐久测试入口和 `-w` 配网门户 HTTP 自测入口，修正测试运行器文档与脚本能力不一致。
- `tests/check_portal_structure.py`：新增测试资产守护检查，确保 mock 保存测试、核心流程耐久测试和统一测试入口不会漂移。
- 验证：`make -C test && ./test/test_domain` 5282 通过 0 失败；`python3 tests/test_portal_config_save.py` 通过；`python3 tests/test_core_flow_endurance.py` 默认 10 分钟通过，20 轮循环，报告见 `tests/reports/core_flow_endurance_20260703_170719.md`；`python3 tests/test_core_flow_endurance.py --cycles 1 --skip-host --interval 0` 快速回归通过；`bash tests/test_runner.sh -d`、`bash tests/test_runner.sh -m` 通过；`check_config_consistency.py` 112 通过 0 失败；`check_portal_structure.py` 132 通过 0 失败；`check_portal_js.py`、`check_nvs_schema.py`、`check_tasks_wdt.py`、`check_board_desc.py` 通过；`python3 -m py_compile tests/test_core_flow_endurance.py tests/test_portal_config_save.py tests/mock_server.py tests/check_portal_structure.py scripts/tools/quality_gate.py scripts/tools/generate_release_docs.py scripts/tools/publish_gitee_release.py` 与 `bash -n tests/test_runner.sh scripts/build_all.sh` 通过；`scripts/build_all.sh --dry-run` 产物预览包含双板型固件和 release 总包；`scripts/build_all.sh` 通过，生成 generic-c3 与 m5stamp-c3 merged bin、SHA256、manifest、`test-report.md`、`core-flow-endurance.md`、`user-manual.md`、`images/` 和 release 总包，`shasum -a 256 -c` 校验 generic、m5stamp、release zip 均 OK；`python3 scripts/tools/publish_gitee_release.py --dry-run` 通过，确认 Gitee Release 待上传附件清单完整。

### Captive Portal 热点名与首屏优化
- `main/radio_ctrl.c`、`main/bikepower_config.h`：SoftAP 从固定 `BikePower` 改为 `BikePower-XXXXXX`，后缀取 AP MAC 后 3 字节，降低手机对同名 Captive Portal 的缓存/探测抑制概率；启动日志打印实际热点名。
- `main/web/app.css`：删除已无 DOM/JS 引用的旧折叠卡片样式，减少内联首页资源体积。
- `tests/check_config_consistency.py`、`tests/check_portal_structure.py`：新增热点名前缀 + MAC 后缀规则检查，以及旧折叠样式不可回归检查。
- `README.md`、`docs/user/`、`docs/dev/`、`tests/README.md`：同步配网热点名说明为 `BikePower-XXXXXX`。
- 验证：`check_config_consistency.py` 109 通过 0 失败；`check_portal_structure.py` 125 通过 0 失败；`check_portal_js.py`、`check_tasks_wdt.py`、`check_nvs_schema.py`、`check_board_desc.py` 通过；`idf.py build` 通过，app 分区剩余 72%；`scripts/flash_latest.sh --no-checks --no-build --capture-seconds 20` 烧录正式固件到 `/dev/cu.usbmodem101` 通过，启动日志无 panic/WDT/Backtrace。

### 固件版本标识
- `main/CMakeLists.txt`：构建时注入 `BIKEPOWER_GIT_SHA`，固件显示信息可追溯到最后一次 Git 提交短 ID。
- `main/bikepower_config.h`、`main/board_detect.c/.h`：新增稳定版 `FIRMWARE_STABLE_VERSION`、修复版 `FIRMWARE_FIX_VERSION` 与 `board_firmware_name()`，统一生成 `板型-v版本-stable稳定版-fix修复版-gGitID` 格式。
- `main/wifi_portal.c`、`main/web/`、`tests/mock_server.py`：`/api/state` 新增 `firmware_name/board/stable_version/fix_version/git_sha`，首页与设置页优先展示完整固件名称，设置页支持长版本名换行。
- `main/ble_bikepower.c`：DIS 固件版本字段改为完整固件名称，方便 BLE 自测与手机工具直接看到板型、版本和 Git ID。
- `scripts/build_all.sh`：Release 合并固件文件名同步改为 `bikepower-c-板型-v版本-stable-fix-gGitID.bin`，版本号只出现一次，SHA256 旁文件和 manifest 使用同一完整文件名。
- `tests/check_config_consistency.py`、`tests/check_portal_structure.py`：新增版本元信息、Release 产物命名和前端展示契约检查。
- 验证：`check_portal_structure.py` 104 通过 0 失败；`check_portal_js.py`、`check_config_consistency.py`、`check_nvs_schema.py`、`python3 -m py_compile tests/mock_server.py tests/ble_selftest.py` 通过；`make -C test && test/test_domain` 1369 通过 0 失败；`stage5_portal_test.py --ip 127.0.0.1 --port 18083` mock 自测 8/8 通过；`idf.py fullclean && idf.py build` 通过，app 分区剩余 73%；`bash -n scripts/build_all.sh`、`scripts/build_all.sh --dry-run` 通过，dry-run 产物名包含板型、单一版本号、stable/fix 标识和 Git ID；`scripts/build_all.sh generic` 通过，生成 `bikepower-c-generic-c3-v4.0.0-stable-fix-g<GitID>.bin`，大小约 1.1M。

### BLE 设备信息模板库
- `main/ble_scanner.c/.h`：新增模板库专用 BLE Central/Observer 能力，支持用户触发的限时扫描、扫描结果缓存、临时连接外部设备并读取 GAP Device Name 与 DIS 厂商/型号/固件/硬件/软件字段，完成后主动断开。
- `main/wifi_portal.c`：接入 `/api/ble-scan/start|stop|results|read`，扫描结果和读取结果以 JSON 返回给前端；模板保存仍走独立 `ble_tpl` NVS namespace。
- `main/web/`：模板库扫描按钮接入真实扫描，前端轮询扫描结果，点击设备后读取基础信息并要求确认别名再保存；保留应用模板与二次确认删除交互。
- `main/ble_scanner.c`、`main/web/app.js`：扫描结果排除未命名 BLE 设备，只展示带 alias/device_name/adv_name 的设备，避免用户误点不可识别广播。
- `components/bikepower_domain/device_template.c/.h`、`main/ble_scanner.c`、`main/web/app.js`：扫描结果进一步限定为包含 CPS 功率、CSC 踏频、HRS 心率或 FTMS 智能骑行台服务的设备；前端保留同样过滤兜底。
- `main/web/app.js`、`main/web/app.css`：扫描结果名称行右侧新增功率/踏频/心率/FTMS 小型圆角图标标签，单设备多服务时并排显示多个标签。
- `components/bikepower_domain/device_template.c`、`main/ble_scanner.c`、`main/web/app.js`：按 MAC 地址和设备名称合并重复模板/扫描广播，避免同一设备因广播包字段不完整产生重复项，并合并服务标记与版本信息。
- `main/web/`：模板库改为设置页子页面，已保存模板与已复制设备信息默认紧凑收起，点击后展开厂商、型号、版本、地址和服务详情；复制后的设备信息只在设置页设备信息分区展示。
- `components/bikepower_domain/device_template.c/.h`：新增 BLE 地址格式化和标准服务 UUID 到模板服务标记的映射辅助函数。
- `sdkconfig.defaults` / `sdkconfig`：启用 NimBLE Central/Observer 角色，并把连接数提升到 2，为“本设备作为 Peripheral + 临时连接外部设备”预留连接资源。
- 验证：`make -C test && test/test_domain` 1377 通过 0 失败；`python3 tests/check_portal_js.py`、`python3 tests/check_portal_structure.py`、`python3 tests/check_config_consistency.py`、`python3 tests/check_nvs_schema.py`、`python3 tests/check_tasks_wdt.py`、`python3 tests/check_board_desc.py`、`python3 -m py_compile tests/mock_server.py tests/ble_selftest.py tests/stage3_conn_test.py` 通过；`python3 tests/stage5_portal_test.py --ip 127.0.0.1 --port 18084` mock 自测 8/8 通过；`idf.py build` 通过，app 分区剩余 72%；`scripts/flash_latest.sh --no-checks --capture-seconds 25` 烧录到 `/dev/cu.usbmodem101` 通过，启动日志无 panic/WDT/Backtrace；`python3 tests/ble_selftest.py` 真机通过；`python3 tests/stage3_conn_test.py` 真机通过。

### Captive Portal 自动弹窗
- `main/wifi_portal.c`：注册 HTTP 404 兜底 handler，未知系统探测路径统一重定向到首页，覆盖 Chrome/Chromium 等新路径和系统探测路径变化，避免只注册固定 10 个 URI 导致多次连接后不弹窗。
- `main/captive_portal.c`：探测重定向改为 `303 See Other` + `Location: /` + 短 body，参考 ESP-IDF captive portal 示例补强 iOS Captive Network Assistant 对“仅空 302”的兼容性；停止 DNS 时先 `shutdown()` 再 `close()`，更稳定唤醒阻塞的 `recvfrom()`。
- `main/radio_ctrl.c`：DHCP Option 114 的 Portal URI 改为静态存储期字符串，满足 ESP-IDF 要求“应用需在 DHCP Server 生命周期内保持 URI 指针有效”。
- `main/wifi_portal.c` / `main/radio_ctrl.c`：新增 `/.well-known/captive-portal` RFC 8910 API，返回 `application/captive+json`，并将 DHCP Option 114 指向该 API；`user-portal-url` 指向 HTML 首页，兼容把 Option 114 当 JSON API 解析的新系统。
- `tests/stage5_portal_test.py` / `tests/mock_server.py`：新增已知探测端点和未知探测路径兜底重定向验证；mock server 同步 303 + body 行为。
- `tests/serial_daemon.py`：macOS 串口返回 `Device not configured` 时主动断开重连，避免守护日志持续刷错但设备日志不再实时写入。
- 验证：`python3 tests/stage5_portal_test.py --ip 127.0.0.1 --port 18081` 在修复前 5/7 失败于空 body 与未知路径 404；补充 Captive Portal API 后 mock 自测 8/8 通过；`check_portal_js.py`、`check_portal_structure.py`、`check_config_consistency.py`、`check_nvs_schema.py` 通过；`make -C test && test/test_domain` 1369 通过 0 失败；`idf.py build` 通过，app 分区剩余 72%。

### 日志体系
- `tests/serial_daemon.py`：新增设备重启 banner 识别，默认插入 `DEVICE REBOOT / BOOT BANNER` 分隔线；新增 `--split-on-reboot` 支持按重启切新 `device_*.log`；新增 panic/WDT/Backtrace/Guru Meditation 等关键字故障快照 `crash_*.log`，并支持 `--no-crash-snapshot` 关闭。
- `tests/test_serial_daemon.py`：新增串口日志守护单测，覆盖重启分隔线、按重启切文件、故障快照生成。
- `scripts/flash_latest.sh`：修复 `set -u` 下 `PORTAL_TEST_AUTO_CONFIG=$TEST_AUTO_CONFIG` 变量名边界解析问题，确保烧录脚本可完成编译、烧录和启动日志抓取。
- `.trae/rules/coding-style.md`、`docs/dev/01-technical-reference.md`、`tests/README.md`：补充固件端日志级别语义、TAG/限频/禁区、主机端日志命名、重启切分、删除保留和故障证据规则。
- 验证：`python3 -m unittest tests/test_serial_daemon.py`、`python3 -m py_compile tests/serial_daemon.py tests/test_serial_daemon.py`、`bash -n scripts/log_daemon.sh scripts/flash_latest.sh`、`git diff --check`、`bash scripts/flash_latest.sh` 通过；真机启动日志 `tests/logs/flash_latest_20260701_204055.log` 无 ERROR/WARN/panic/WDT/Backtrace。

### 网页端
- `main/web/`：恢复设备名称“文本展示 → 右侧编辑 → 对勾确认”的交互，不再默认展示为直接输入框；确认后随“保存设置”持久化。
- `main/web/`：物理按钮和 LED 指示灯配置改为默认收起的折叠卡片，点击卡片标题才展开编辑，减少设置页首屏信息密度。
- `main/web/app.css`：优化设置页视觉层次，增加浅蓝渐变头部、设备名称信息卡、折叠标题栏和暗色模式适配。
- `tests/check_portal_structure.py`：新增设备名称确认交互与折叠卡片默认收起的静态契约检查。
- `main/web/`：修复自定义配速机器人 W/kg 修改后下拉框仍显示旧区间的问题；新增自定义机器人昵称输入，保存后下拉框显示新昵称与当前 W/kg 范围。
- `components/bikepower_domain/`、`main/nvs_store.c`、`main/wifi_portal.c`：新增 `custom_pacer_name` 配置字段，贯通默认值、校验、序列化、NVS 持久化与 `/api/state` / `/api/config`。
- `tests/`：补充 host 单测、门户结构检查、NVS schema 检查、mock server 与配网自测对自定义昵称/区间契约的覆盖。
- 验证：`test/test_domain` 1322 通过 0 失败；`check_portal_js.py`、`check_portal_structure.py`、`check_nvs_schema.py`、`check_config_consistency.py`、`check_tasks_wdt.py`、`check_board_desc.py` 全绿；`stage5_portal_test.py --ip 127.0.0.1 --port 18080` mock 自测 5/5 通过；`flash_latest.sh --capture-seconds 20` 编译/烧录通过，启动日志 `tests/logs/flash_latest_20260701_221449.log` 无 panic/WDT/Backtrace；`ble_selftest.py` 通过。
- `main/web/`：底部导航由“首页 / 更多 / 关于”重构为“首页 / 设置”两 Tab；原“更多”和“关于”并入设置页，设置页内分为“用户资料 / 设备信息 / 关于”三级内容入口。
- 设备名称编辑从关于页挪入“设置 → 设备信息”，与固件版本同组展示；“用户资料”保留体重、FTP、阈值心率和物理按钮调功步进。
- 首页进一步压缩卡片、输入、步进器和分段控件高度，减少固定模式首屏滚动压力。
- `tests/check_portal_structure.py` 增加前端信息架构静态检查，锁定 2 Tab 和设置页三分区结构。
- `main/web/`：设备扩展设置从折叠卡片改为菜单入口 + 子页面，物理按钮、LED 指示和设备模板独立进入，减少设备信息页首屏拥挤；设置页底部操作区加大留白避免遮挡子页面内容。

### 新增（自定义配速档位）
- 在 5 个预设配速机器人（coco/yumi/jacques/genie/constance）外新增第 6 档「自定义」（id=custom，index=5）：用户可自填 W/kg 下限+上限（1.0~7.0，每档 0.1），road 模式按 `weight × 自定义W/kg` 输出功率。
- `components/bikepower_domain/`：`domain_config.h` 新增 `PACER_INDEX_CUSTOM/RIDE_TYPE_COUNT/CUSTOM_WKG_*`；`profile_t` 增 `custom_wkg_low/high` 字段与 `profile_set_custom_wkg`/`profile_effective_wkg`；`profile_ride_type_index`/`set_ride_type_str` 循环改 `RIDE_TYPE_COUNT`（含 custom）；`build_road`/`reset_mode_state` 改用 `profile_effective_wkg`；`get_current_pacer` 自定义档返回 "Custom"。
- `config_store.c/.h`：`config_data_t` 增 `custom_wkg_low/high`，defaults/validate（夹紧 + low≤high）/serialize（栈缓冲 352→416）/deserialize 同步。
- `main/nvs_store.c` + `main/bikepower_config.h`：新增 `NVS_KEY_CUSTOM_WKG_LO/HI`（"cwkglo"/"cwkghi"）与双向映射。
- `main/wifi_portal.c`：`/api/state` 顶层输出 `custom_wkg_low/high`，pacers 数组追加 custom 档；`apply_json_fields` 先于 ride_type 解析自定义范围。
- `main/web/`：road 页配速档位下拉新增「自定义」，选中后展开「W/kg 下限/上限 ±[−][+]」步进器（0.1 一档），实时显示功体比与预计功率区间。
- `tests/mock_server.py` 同步 custom 档与字段；`test/test_domain.c` 新增自定义档切换/功率范围/越界夹紧断言（host 单测 1284 通过）。

### 新增（调功步进可配置，可配网调整并持久化）
- `components/bikepower_domain/`：新增 `power_step` 引擎字段与 `power_engine_set_power_step` setter（越界夹紧 `[POWER_STEP_MIN, POWER_STEP_MAX]` = 5~50W，默认 20W）；`domain_config.h` 新增 `POWER_STEP_MIN/MAX/DEFAULT`；`config_store` 三处（defaults/validate/serialize/deserialize）同步，serialize 栈缓冲 320→352。
- `main/app_state.c`：物理按钮短按 −步进、长按连续 +步进 改用 `s_engine->power_step`（原硬编码 `POWER_STEP_W`）。
- `main/nvs_store.c` + `main/bikepower_config.h`：新增 `NVS_KEY_POWER_STEP`（"pstep"）与 engine↔config 双向映射。
- `main/wifi_portal.c`：`/api/state` 输出 `power_step`；`apply_json_fields` 解析 `power_step`（任意模式接受、setter 夹紧）。
- `main/web/`：「更多」页新增「物理按钮 · 调功步进 ±[−][+]」步进器（5W 一档，5~50W）。
- `tests/mock_server.py` 同步 `power_step` 字段与 `/api/config` 接受；`test/test_domain.c` 新增调功步进 setter 边界与 config 往返断言（host 单测 1177 通过）。

### 修复
- 修复配速机器人（road 模式）在网页端完全不生效的缺陷：此前「更多」页的机器人下拉框只写 `profile_ride_type`，而该字段仅在 `mode==road` 时被 `build_road` 使用，但前端无任何切换 `mode` 的入口（`STATE.mode` 恒为 `/api/state` 回显值），导致选择任何档位都不改变输出。现首页顶部新增「固定模式 / 配速机器人」分段控件，真正驱动引擎 `mode`。

### 新增（固定模式浮动幅度，可配网调整并持久化）
- `components/bikepower_domain/power_engine.c/.h`：新增 `power_float` / `cadence_float` / `hr_float` 三个浮动幅度字段与 `power_engine_set_power_float/set_cadence_float/set_hr_float` setter；新增 `fluct_walk_t` 有界平滑随机游走状态。
- `build_steady` 改用有界平滑随机游走替代逐拍随机：每 `FLUCT_WALK_HOLD_LOOPS` 拍在 `[-amp,+amp]` 带内重采样目标，再一阶指数逼近（`FLUCT_WALK_TAU`），输出恒在 `[基准−浮动, 基准+浮动]` 内平稳变化，`amp=0` 时恒定。
- `hr_model_steady_user` 增加 `amp` 参数，固定心率按浮动幅度平稳波动，`amp=0` 恒定。
- `components/bikepower_domain/include/domain_config.h`：新增 `POWER_FLOAT_*` / `CADENCE_FLOAT_*` / `HR_FLOAT_*` 范围与默认、`FLUCT_WALK_TAU/HOLD_LOOPS`，移除旧 `STEADY_USER_HR_FLUCT_LO/HI`。
- `config_store.c/.h`：`config_data_t` 增加三浮动字段，`defaults/validate/serialize/deserialize` 同步（serialize 栈缓冲 256→320）；`CONFIG_VERSION` 保持 5（additive，旧配置缺键回落默认不重置）。
- `main/nvs_store.c` + `main/bikepower_config.h`：新增 `NVS_KEY_POWER_FLOAT/CADENCE_FLOAT/HR_FLOAT`（均 ≤15 字符）与 engine↔config 双向映射。

### 网页端
- `main/wifi_portal.c`：`/api/state` 输出 `power_float/cadence_float/hr_float`；`apply_json_fields` 解析三浮动字段（任意模式接受、setter 内夹紧）。
- `main/web/index.html + app.css + app.js`：首页「固定/机器人」分段切换；每卡片内联「浮动 ± N [−][+]」步进器（心率浮动仅锁定心率时显示）；road 模式显示配速档位选择 + 实时功体比/预计功率区间；ERG 模式显示只读提示。
- 关于页重写为 4 页：设备信息+三种模式 / 功率→心率关联 / 算法逻辑说明 / 使用与注意；内容填充满屏，分页圆点固定在底部导航栏上方。
- `tests/mock_server.py`：同步三浮动字段、`hr_locked`、真实五档位机器人，`/api/config` 接受 `mode/hr_lock/*_float`。

### 测试
- `test/test_domain.c`：新增 `test_float_setters`，更新 `hr_model_steady_user` 新签名调用、steady 快照浮动断言、config 往返浮动字段断言。host 单测 1265 通过 0 失败；门户结构/JS/配置一致性静态门禁全绿。

## [4.0.0] - 2026-06-30

### 移除（不向后兼容）
- 移除在线 OTA 功能：删除 `main/ota_downloader.c/.h`、`main/ota_update.c/.h` 及领域层 `ota_version.c/.h`、`ota_selftest.c/.h`。
- 移除家庭网络配置：`/api/wifi/*`（扫描/选网/测试连接/保存凭证）一并删除（其唯一用途是为 OTA 提供 STA 凭证）。
- `main/wifi_portal.c` 删除 `/api/ota/check|status|upgrade`、`/api/wifi/*` 路由与异步任务，及死路由 `/api/draft`。
- `main/radio_ctrl.c/.h` 删除 STA 相关全部代码（`radio_ctrl_sta_connect/disconnect`、`radio_ctrl_enter_sta_exclusive`、`radio_ctrl_wifi_scan`）。
- `main/nvs_store.c/.h` 删除家庭 WiFi 凭证读写；`main/bikepower_config.h` 删除 OTA 常量与家庭 WiFi namespace/key。
- `main/app_main.c` 删除 OTA 启动自检确认/回滚调用。
- 前端 `main/web/`：删除「升级」「WiFi」视图、对应导航项、`/ota` `/wifi` 路由、`captureDraft` 之外的 draft 提交，及旧版未引用 CSS。

### 分区表与构建
- `partitions.csv` 由双 OTA（`ota_0`/`ota_1`/`otadata`）改为单 `factory` 分区，Flash 仍维持 4MB，app 可用空间从 1.75MB 提升到约 3.875MB。
- `sdkconfig.defaults` 删除 `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE`；`main/CMakeLists.txt` 删除 `app_update`/`esp_https_ota`/`esp_http_client`/`mbedtls` 组件依赖。
- 固件版本号升至 `v4.0.0`（分区表不兼容，需 `erase_flash` 全量重新烧录，不能走 OTA 平滑迁移）。

### 测试与文档
- 删除 `tests/ota_flow_test.py`、`tests/ota_local_mock.py`、`tests/ota_serial_monitor.py` 与 `docs/user/04-ota-user-guide.md`、`docs/archive/05-ota-implementation-plan.md`。
- 同步清理 `tests/check_config_consistency.py`、`tests/check_portal_structure.py`、`tests/check_nvs_schema.py`、`tests/mock_server.py`、`tests/stage5_portal_test.py`、`scripts/build_all.sh`、`scripts/flash_latest.sh`、`scripts/tools/quality_gate.py`、`test/test_domain.c` 中的 OTA/WiFi 引用。
- host 单测 1127 通过 0 失败；门户结构/JS/配置一致性/NVS schema/任务 WDT/板型静态门禁全绿。
- 方案文档见 [docs/archive/07-remove-ota-plan.md](docs/archive/07-remove-ota-plan.md)。

## [3.2.0] - 2026-06-29

### 重构（配网门户前后端分离）
- `main/wifi_portal.c` 大幅瘦身（2277 → 1076 行）：21 个 `snprintf` 拼 HTML 的 handler 全部改为 15 个 `/api/xxx` JSON 接口，C 侧不再含任何 HTML/CSS/JS 字符串。
- 新增 `main/web/` 目录存放前端三件套：`index.html`（SPA 入口，含 `<!-- INLINE_CSS -->` 与 `<!-- INLINE_JS -->` 占位符）、`app.css`（统一所有视图样式）、`app.js`（SPA 路由 + `XMLHttpRequest` 调用 `/api/xxx` 自行渲染）。
- 新增 `scripts/inline_static.py`：编译时把 `app.css` 与 `app.js` 内联到 `index.html`，生成 `main/web_index_html.h`，C 侧 `GET /` 直接吐出整页 HTML。
  - 采用内联方案而非外部 `.css/.js` 链接：iOS Captive Portal WebView 不加载外部资源，必须单文件。
- 更新 `main/CMakeLists.txt`：`add_custom_command` 调用 `inline_static.py` 生成头文件，依赖 `web/index.html + app.css + app.js`。注意 `add_custom_command` 必须放在 `idf_component_register` 之后，否则 ESP-IDF 在 `component_get_requirements` 阶段报 `command is not scriptable`。

### 路由契约变更（不向后兼容）
- 旧路由 `/save /scan /connect /status /ota /more /about /ui/module /success /closing /draft /time /renew /mem_stats` 全部废弃。
- 新路由统一前缀 `/api/`，POST 接口返回 JSON `{"ok":true}` 或 `{"status":"..."}`，不再返回 302 重定向。
- `GET /` 由「拼首页 HTML」改为「吐内联 HTML 整页」，前端 SPA 通过 `location.hash` 切换视图。

### 测试体系更新
- `tests/check_portal_js.py` 重写：直接对 `main/web/app.js` 跑 `node --check`，不再从 C 字符串提取 `<script>` 块。
- `tests/check_portal_structure.py` 重写：校验 `index.html` 基础结构 + 占位符、`wifi_portal.c` 路由表完整性、`app.js` 前端 API 调用完整性（35 项断言全绿）。
- `tests/stage5_portal_test.py` 重写：适配新 JSON 路由，`/api/draft` 改为 POST JSON 验证 `{"ok":true}`。
- `tests/ota_flow_test.py` 重写：静态部分校验 `app.js` 中 OTA 函数定义与 API 调用一致性，动态部分校验 `/api/ota/check|status|upgrade` 状态机。
- 新增 `tests/mock_server.py`：~250 行 Python 标准库 `http.server` 实现，复刻全部 `/api/xxx` 接口返回假数据，前端可在本地不烧设备调试。Mock 行为：OTA 检查 2s 后转 `done has_update=true`，WiFi 扫描 1.5s 后返回 3 个假 AP，WiFi 连接 2s 后 `connected=true`。

### 文档同步
- `README.md` 目录结构补充 `main/web/` 子目录。
- `docs/04-technical-reference.md` 第 8.3 节路由表更新为 v3.2.0 的 15 个 `/api/xxx` 接口，删除旧 21 路由描述。
- `main/bikepower_config.h` `FIRMWARE_VERSION` 由 `3.1.8` 升至 `3.2.0`。

### 测试报告（本轮审计）
- 静态门禁：`check_portal_js.py`、`check_portal_structure.py`（35 通过 0 失败）、`ota_flow_test.py --static`（ALL PASS）、`check_config_consistency.py`（56 通过 0 失败）全部通过。
- Mock server 烟雾测试：`tests/mock_server.py --port 8099` 启动后，全部 `/api/xxx` 端点响应符合契约，OTA/WiFi 扫描/WiFi 连接异步状态机正确推进，Captive Portal `/generate_204` 返回 302 Location: `/`。
- 编译：`idf.py build` 通过，app 大小 `0x131de0`，OTA 分区剩余 32%。

### 已知限制
- 配网页面 HTML/CSS/JS 仍以字符串内联到固件，未启用 gzip 压缩（待后续优化）。
- 前端无构建工具链（无 webpack/vite），`app.js` 手写 ES5 兼容 iOS Captive Portal WebView，不使用 ES6 模块。

### 项目结构与文档梳理（2026-06-29）
- 评估 `test/` 与 `tests/` 目录合并方案，结论**不合并**：
  - `test/` 按 ESP-IDF 生态约定保留给领域层 host 单测（纯 C，`test_domain.c` + `Makefile`，产物已 gitignore）。
  - `tests/` 放所有需要外部依赖（Python/bleak/pyserial/Node）的设备测试、静态门禁、mock、串口工具。
  - 合并需修改 15+ 文件路径引用（规则、文档、skill、quality_gate.py、test_runner.sh、.gitignore），风险高于收益；Makefile 路径反而要从 `../components/` 变 `../../components/`。
- 重写 `tests/README.md`：按 7 大分类组织（A 静态门禁 / B 动态自测 / C OTA 全流程 / D 本地 Mock / E 串口日志 / F 压力测试 / G 运行器），新增典型场景与 Q5（本机不能切换 WiFi 时用 mock_server）、Q4（bleak 超时重置蓝牙），附「test/ 与 tests/ 合并评估」专章。
- 重写 `docs/INDEX.md`：补全 workflows/ 全部 7 个流程规则索引、domain/ 2 个领域规则索引、test-coverage-analysis.md、tests/README.md、test/test_domain.c 入口；区分治理层（tier-1）/项目层（tier-2）规则。
- `.trae/rules/general-rules.md` 项目版本号 `v3.1.8 → v3.2.0`。

## [3.1.8] - 2026-06-28

### 测试（Portal 静态检查补强）
- `tests/check_portal_structure.py` 新增 `--file` 参数，便于用临时样本做回归验证。
- TC-3d 新增 Portal 回归检查：保存成功强反馈文案、`/ota/upgrade/status` 升级进度端点、OTA changelog JSON/HTML 转义链路、`/more` 个人信息前端范围校验。
- RED 验证：临时移除“已保存到设备”文案后，`python3 tests/check_portal_structure.py --file <tmp>` 正确失败。

### 测试报告（Portal 静态检查补强）
- `python3 tests/check_portal_structure.py`：46 通过、0 失败。
- `python3 tests/check_portal_js.py`：11 个 script 块语法全通过。
- `python3 tests/check_config_consistency.py`：87 通过、0 失败。
- `python3 scripts/tools/quality_gate.py`：通过；`idf.py build` 通过，host 单测 1154 断言通过，静态门禁聚合全绿；仅提示当前有本次测试/文档改动未提交。

### 改进（第八轮 docs 入口一致性）
- `README.md`、`docs/INDEX.md`、`PROGRESS.md`、`docs/user/04-ota-user-guide.md`、`docs/dev/01-technical-reference.md` 同步最近能力入口描述：OTA 升级进度反馈、OTA/WiFi JSON 与 XSS 加固、配置 JSON 序列化、静态门禁聚合、Release build_all 标准化、`/more` 校验、保存生效强反馈和 P0 真机验收清单。
- 本轮只改文档/入口说明，不新增文档，不改 C 代码。

### 测试报告（第八轮 docs 入口一致性）
- `python3 tests/check_config_consistency.py`：87 通过、0 失败。
- `python3 scripts/tools/quality_gate.py`：通过；`idf.py build` 通过，host 单测 1154 断言通过，静态门禁聚合全绿；仅提示当前有本次文档改动未提交。

### 改进（第七轮 P0 真机验收清单）
- `PROGRESS.md` 新增“第七轮 P0 真机验收清单（当前交付口径）”，集中区分已就绪交付物与待人工确认项，覆盖按钮/LED、配网、Captive Portal 多系统弹窗、OTA 真机验证、72h 老化和 Release 人工步骤。
- `PROGRESS.md` 修正阶段3二次确认说明，当前版本会进入阶段5配网链路，不再保留旧阶段“wifi_trigger 未注册”的过时描述。

### 测试报告（第七轮 P0 清单整理）
- `python3 tests/check_config_consistency.py`：87 通过、0 失败。
- `python3 scripts/tools/quality_gate.py`：通过；`idf.py build` 通过，host 单测 1154 断言通过，静态门禁聚合全绿；仅提示当前有本次文档改动未提交。

### 新增（部署脚本）
- 新增 `scripts/flash_latest.sh`：自动探测 ESP-IDF 路径和 Espressif USB JTAG/serial 串口，默认运行快速静态门禁、编译正式固件、烧录开发板并抓取启动日志。
- 脚本支持 `--erase`、`--monitor`、`--no-checks`、`--capture-seconds`、`--ota-test-auto-config` 等选项，避免手工反复输入 `idf.py build/flash/monitor`。
- `README.md` 烧录章节改为优先推荐一键脚本，同时保留手动 `idf.py` 流程。

### 修复（OTA 触发与射频独占保护）
- `main/wifi_portal.c` 修复 `/ota/upgrade` 创建 `ota_upgrade_task` 后未检查返回值的问题：内存不足或任务创建失败时不再向用户展示“正在升级”的假成功页，而是返回错误页并恢复 `s_closing=false`。
- `main/radio_ctrl.c/.h` 新增 `radio_ctrl_ble_suspended()`：OTA 独占 STA 或共存失败兜底主动停 BLE 后，`app_main` 不再误判为 BLE 故障并自动重启 NimBLE，避免 OTA 下载期间 BLE 与 STA 抢射频。
- 网络/OTA 辅助任务统一使用 `TASK_PRIO_NET`，TC-3g 对 `xTaskCreate` 栈大小、优先级和错误检查全绿。

### 改进（规则、文档与测试自动化）
- `AGENTS.md`、`.trae/rules/*`、`PROGRESS.md`、`docs/dev/01-technical-reference.md` 同步当前 v3.1.8 事实：普通配网走 coex 共存且 BLE 不停，OTA 独占 STA 才停 BLE；修正旧版“必须先停 BLE/配网后重启恢复”的过时描述。
- `tests/stage3_conn_test.py` 支持 `--port/-p` 并自动扫描 Espressif USB JTAG/serial 串口，修复 Linux 下默认写死 `/dev/cu.usbmodem101` 导致连接事件验证误失败。
- 新增 `tests/ota_local_mock.py`：从 `main/wifi_portal.c` 提取真实 `/ota` 页面 JS，在 localhost mock `/ota/check`、`/ota/status`、`/ota/upgrade`，无需连接 BikePower 热点即可验证 OTA 页面流程。
- 真机流程记录：测试固件 `OTA_TEST_AUTO_CONFIG=ON` 可自动进配网，串口确认 v3.1.8、BLE 广播、SoftAP/DNS/HTTP 启动，配网态堆约 116KB；本机 NetworkManager 连接 BikePower 后会因无互联网/路由切换不稳定，后续 OTA 页面流程改用本地模拟验证。

### 测试报告（本轮审计）
- Host 单测：`tests/test_runner.sh -d`，1088 通过、0 失败。
- 静态门禁：`check_portal_js.py`、`ota_flow_test.py --static`、`check_portal_structure.py`、`check_nvs_schema.py`、`check_board_desc.py`、`check_tasks_wdt.py`、`check_config_consistency.py` 全部通过。
- 编译：正式固件 `idf.py build` 通过，app 大小 `0x136a80`，OTA 分区剩余 31%；测试固件 `idf.py build -DOTA_TEST_AUTO_CONFIG=ON` 通过，app 大小 `0x136b90`。
- 真机：`idf.py -p /dev/ttyACM0 flash` 成功；`ble_selftest.py` 五服务/DIS/FTMS ERG 全通过；`stage3_conn_test.py -p /dev/ttyACM0` 连接事件通过。
- 部署脚本：`./scripts/flash_latest.sh --port /dev/ttyACM0` 成功完成快速静态门禁、正式固件 build、flash 和 15s 启动日志抓取；随后 `python3 tests/ble_selftest.py` 通过。
- 本地 OTA 模拟：`python3 tests/ota_local_mock.py --self-test` 通过，命中 `/ota`、`/ota/check`、`/ota/status` 轮询和 `/ota/upgrade`。

### 修复（OTA 版本检查失败：HTTP 302 重定向）
- `main/ota_downloader.c` 修复 Gitee `latest.json` 返回 302 时被当错误处理导致「无法获取版本信息」：ESP-IDF `esp_http_client` 的 `disable_auto_redirect=false` 不足，需显式设 `max_redirection_count`（默认 0 不重定向）。
- `check_version` 和 `download_and_upgrade` 两处 HTTP 客户端配置均添加 `.max_redirection_count = 10`，跟随 Gitee raw URL 的 302 跳转到实际文件位置。
- 真机日志确认：修复前 `latest.json HTTP 302 content_length=444`（读到重定向页 HTML）→ 修复后跟随重定向拿到真实 JSON。

### 修复（配网页面 JS 语法错误：检查更新按钮无反应）
- `main/wifi_portal.c` `/ota` 页 `pollStatus` 函数结尾多余的 `}` 导致 `setInterval(function(){...},2000)` 的 `)` 失配，整个 `<script>` 块报 `missing ) after argument list`，「检查更新」按钮点击完全无反应。
- 历史教训已记入 TC-3a 规则：任何 `main/wifi_portal.c` 改动必须先跑 `tests/check_portal_js.py` 静态检查。

### 新增（测试体系：覆盖率目标 90% + Loop 模式流程）
- 抽取 OTA 纯逻辑到领域层（host 可测）：
  - `components/bikepower_domain/ota_version.c/.h`：语义版本比较（从 `main/ota_update.c` 抽取），覆盖防降级核心逻辑。
  - `components/bikepower_domain/json_miniparse.c/.h`：latest.json 解析（从 `main/ota_downloader.c` 抽取 static 函数），覆盖版本检查字段提取。
- `test/test_domain.c` 新增 `test_ota_version_compare`（13 断言）+ `test_json_miniparse`（13 断言），host 单测断言数 581 → 946。
- 新增 `tests/check_config_consistency.py`（TC-3c 常量一致性静态检查）：56 项校验 `bikepower_config.h` / `domain_config.h` / `README.md` / `docs/` 之间常量值一致，防止文档与代码漂移。
- 新增 `docs/dev/03-test-coverage-analysis.md` 测试覆盖率分析文档：模块清单、覆盖率矩阵、当前 28% → 目标 90% 路径、Loop 模式测试建立流程。
- 更新 `.trae/rules/workflows/test-coverage.md`：TC-1 覆盖对象新增 ota_version/json_miniparse，新增 TC-3c 常量一致性规则，新增「覆盖率目标与现状」+「Loop 模式测试建立流程」章节。
- 抽取按钮按压时长分类到领域层（host 可测）：
  - `components/bikepower_domain/button_logic.c/.h`：短按/中区间/长按分类、REPEAT 调功判定、确认窗口超时（从 `main/app_state.c` 抽取）。
  - `main/app_state.c` `BTN_UP`/`BTN_REPEAT`/`app_state_tick` 改为调用领域层函数，消除硬编码阈值比较。
  - `test/test_domain.c` 新增 `test_button_logic`（18 断言），覆盖 500/2000ms 边界与自定义阈值。
- 抽取 LED 模式映射到领域层（host 可测）：
  - `components/bikepower_domain/led_pattern.c/.h`：pattern→GRB 颜色映射、闪烁节拍判定、初始 on 状态（从 `main/led.c` 抽取）。
  - `main/led.c` `led_output`/`led_task` 改为调用领域层函数，删除 `s_color_slow`/`s_color_solid`/`s_color_fast` 静态数组（颜色映射统一由领域层提供）。
  - `test/test_domain.c` 新增 `test_led_pattern`（15 断言），覆盖 4 种灯效颜色 + 闪烁周期边界 + 初始状态。
- `docs/dev/03-test-coverage-analysis.md` 更新覆盖率矩阵：领域层 864→944 行（+button_logic 38 + led_pattern 42），自动化覆盖率 27.7%→30.0%，host 单测断言 946→979。

### 改进（OTA 升级方式精简：仅保留在线下载）
- 移除 `/ota/upload` 路由及上传固件 bin 文件方式，统一为 HTTPS 在线下载升级，消除「上传 vs 在线」两种入口的认知冲突。
- `main/ota_update.c` 大幅精简：删除 multipart 流式上传、`ota_update_handle_upload`、`OTA_RECV_CHUNK`/`OTA_HEADER_BUF_LEN`/`OTA_FIRMWARE_MAX` 等上传相关实现与常量；仅保留自检确认/回滚逻辑，版本比较已抽到领域层。
- `main/wifi_portal.c` 修复防降级漏洞：`ota_check_task` 由 `strcmp != 0`（仅判断不同，含降级）改为 `ota_version_compare > 0`（仅远端更新才提示），避免误判降级为「有更新」。
- `main/wifi_portal.c` `h_ota_check`/`h_ota_upgrade` 不再接收表单 `ssid`/`psk` 参数，统一从 NVS 读取已配置的家庭 WiFi 凭证；未配置时返回错误引导去 `/more` 配置。
- `main/wifi_portal.c` `/ota` 页面重构：移除上传卡片与上传 JS，凭证改为只读展示已配置 SSID；未配置时显示「去配置家庭网络」入口；前端 `checkUpdate`/`startUpgrade` 不再发送凭证。
- `main/wifi_portal.c` `/more` 菜单「固件升级」描述由「上传新固件 bin 文件」改为「在线检查并下载最新固件」。
- `docs/user/04-ota-user-guide.md` 重写为在线下载流程，移除上传步骤与同版本重刷说明。
- `.trae/rules/general-rules.md` 模块树 `ota_update.c/.h` 描述更新为「自检确认/回滚 + 语义版本比较工具」。

### 修复（安全）
- `wifi_portal.c` h_ota 路由不再明文回显家庭 WiFi 密码到 HTML input value，避免 SoftAP 开放网络下密码泄露；密码框留空时从 NVS 加载已保存密码。
- `nvs_store.c` `nvs_store_load_wifi_cred` 支持 psk=NULL 可选参数，用于只加载 SSID 不暴露密码的场景。

### 新增（家庭网络配置 + WiFi 扫描优化）
- `/ui/module?name=wifi` 家庭网络面板：自动扫描周边 WiFi（信号最强前 10），用户选择后输入密码测试连接，凭证保存到独立 namespace `wifica`。
- `radio_ctrl.c` 新增 `radio_ctrl_wifi_scan`：APSTA 模式扫描，首次扫描时创建 STA netif，完成后切回 AP-only。
- `radio_ctrl.c` 新增 `radio_ctrl_sta_connect`：STA 连接家庭路由器获取 IP，用于 OTA 在线检查。
- WiFi 扫描/连接改为异步任务，避免阻塞 HTTP 线程导致 fd 耗尽。

### 改进（fd 耗尽修复）
- `wifi_portal.c` 所有 HTTP 路由（20 个）统一添加 `Connection: close` 头，强制关闭连接释放文件描述符，解决 `httpd_accept_conn: error in accept (23)`。

### 新增（Captive Portal 自动弹配网页）
- 自研轻量 DNS 服务器（`main/captive_portal.c`）：UDP 53 监听，所有 A 记录查询应答 192.168.4.1，手机连上 SoftAP 后任意域名都指向配网入口。零第三方依赖，DNS 任务栈 3072 字节，固件增量 ~2KB。
- OS 探测端点覆盖：注册 10 个主流系统连通性探测端点（`/generate_204` Android、`/hotspot-detect.html` iOS、`/ncsi.txt` Windows、`/canonical.html` Firefox 等），统一 302 重定向到配网首页，触发系统自动弹出 Captive Portal 窗口。
- DNS 生命周期集成到 `radio_ctrl`：AP 启动后启动 DNS 劫持，退出配网时停止，与配网会话同生命周期。DNS 启动失败降级为手动输入 IP 配网。

### 改进（4MB Flash OTA 分区表）
- `partitions.csv` 从 2MB factory 布局改为 4MB OTA 布局：`ota_0`/`ota_1` 互切（各 1.75MB）+ `otadata`，无 factory 分区。固件 1017KB，每分区 45% 空闲。首次烧录需 `esptool.py erase_flash`。
- `sdkconfig.defaults` 启用 `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE`：新固件首次启动处于 `ESP_OTA_IMG_PENDING_VERIFY`，应用自检通过调 `esp_ota_mark_app_valid_cancel_rollback` 确认；未确认即重启则 bootloader 自动回滚。
- `sdkconfig.defaults` 启用 `CONFIG_ESPTOOLPY_FLASHSIZE_4MB`。

### 改进（ESP-IDF 升级）
- ESP-IDF v5.5.1 → v5.5.4：phy_version 1201→1232，BT controller 2edb0b0→b7de11e，工具链 esp-14.2.0_20241119→esp-14.2.0_20260121。固件体积 +2.8KB（0xf7350→0xf7e60），编译/真机验证通过。
- 配网启动/停止路径加堆内存诊断日志（`wifi_portal.c`/`radio_ctrl.c`），便于内存监控。

### 新增（OTA 升级实现）
- `main/ota_update.c`：multipart/form-data 固件上传，流式写入 ota_1（不整包驻留内存，峰值 ~4KB）；解析 `esp_app_desc_t.version` 与 `FIRMWARE_VERSION` 比较，拒绝降级（<当前版本），同版本允许重刷。
- 自检回滚：新固件首次启动处于 `ESP_OTA_IMG_PENDING_VERIFY`，BLE 启动失败立即 `esp_ota_mark_app_invalid_rollback`；启动 10s 自检窗口到期未 abort 则 `esp_ota_mark_app_valid_cancel_rollback` 确认。
- 配网门户集成 `/ota` 路由：Web 上传固件页面，保存即升级，设备重启进新固件。WiFi 退出路径不变（done 回调 → ST_BLE_ACTIVE）。
- 真机验证：v3.1.4→v3.1.5 升级成功，v3.1.5→v3.1.4 降级被拒，自检确认有效。

### 修复（OTA 版本同步）
- `CMakeLists.txt` 强制 `PROJECT_VER` 从 `bikepower_config.h` 提取 `FIRMWARE_VERSION` 宏：原 `git describe` 含后缀导致 `esp_app_desc.version` 与宏不一致，防降级比较基准错乱。修复后 `app_desc.version=3.1.5` 与宏严格一致。
- 移除 `OTA_DEBUG` 调试 message，出正式固件 v3.1.5（无自动配网，靠按钮触发）。
- `OTA_TEST_AUTO_CONFIG` 改为 CMake option（默认 OFF）：正式发版编译不带，测试编译传 `-DOTA_TEST_AUTO_CONFIG=ON` 启用启动自动配网，支持 OTA 全流程自动化测试（升级+降级保护+版本确认），正式固件行为不受影响。

### 改进（文档）
- 新增 `docs/09-memory-and-feature-assessment.md`：各场景内存实测、满负载分析、OTA/Captive Portal/FTMS 扩展可行性评估与规划建议。
- 新增 `docs/10-ota-implementation-plan.md`：OTA 升级与 Captive Portal 落地方案，含分区表设计、multipart 上传协议、状态机扩展、回滚自检、防降级、实施步骤清单。

## [3.1.3] - 2026-06-27

### 改进（WiFi/BLE 共存配网，设备不重启）
- 配网期间 BLE 保持在线继续通知，骑行 App 全程不断连。原方案进入配网会停 BLE + 配网结束 `esp_restart()`，现改为共存模式（`CONFIG_ESP_COEX_SW_COEXIST_ENABLE`），coex 模块按时间片仲裁 WiFi/BLE 射频。
- 配网结束（保存成功或 180s 超时）不再重启设备：`wifi_portal` 通过 done 回调投递 `APP_EVT_WIFI_DONE`，状态机收到后调用 `radio_ctrl_exit_wifi` 关闭 HTTP + SoftAP，回到 `ST_BLE_ACTIVE`。
- 配置变更实时生效：网页表单提交后通过 `power_engine_set_*` 系列 setter 同步内存与 NVS，主循环 50ms 周期通过 BLE 通知新值，无需重启。
- 失败兜底：仅当共存模式下 `radio_ctrl_start_wifi_ap()` 返回错误（资源耗尽/初始化失败）时，降级为旧独占方案（停 BLE + 重试 + 必要时 `esp_restart`）。

### 改进（配网页面交互）
- 首页底部按钮拆分为"保存设置"（仅保存+实时生效，不关 WiFi，可继续修改）和"保存并关闭 WiFi"（保存+实时生效+5s 后关 WiFi 回到 BLE）两个按钮，通过 `formaction` 区分目标路由。
- 去掉"恢复默认"按钮及对应 `resetForm` 函数，简化界面操作。
- 保存成功后首页 URL 带 `saved=1` 参数触发 toast 提示"已保存并实时生效"，2s 自动消失。

### 修复（代码逻辑漏洞）
- `wifi_portal.c` `h_home` 缺 `s_closing` 守卫：关 WiFi 收尾阶段浏览器刷新首页会续期 deadline 破坏收尾流程。修复：开头加守卫，收尾期间刷新跳转成功页。
- `wifi_portal.c` `h_draft` 草稿污染引擎：`apply_form_fields` 置 dirty 后主循环 10s 心跳会自动落盘 NVS，违反草稿语义。修复：草稿后立即 `power_engine_clear_dirty`。
- `wifi_portal.c` NVS 失败回滚 BLE 跳变：`apply_form_fields` 已改 `s_engine` 并触发 BLE 通知，回滚后下次通知旧值造成跳变。修复：改写临时副本，NVS 成功后才 swap 回主引擎。
- `wifi_portal.c` `send_save_error` 返回 `ESP_FAIL` 导致 httpd 重复发错误响应。修复：改返回 `ESP_OK`（500 响应已通过 SEND 完整发送）。
- `ble_bikepower` 设备名网页修改后不实时生效：BLE 广播名只在启动时调一次。新增 `ble_bikepower_refresh_device_name()`，保存路径检测设备名变化时刷新 GAP 服务+重启广播。
- `nvs_store.c` NVS 并发竞争：app_main 主循环（按钮调功 dirty 落盘）与 httpd 任务（网页保存）并发 `nvs_store_save` 无锁。修复：`StaticSemaphore` 互斥保护，100ms 超时跳过保留 dirty。
- `radio_ctrl.c` `esp_netif_deinit` 无条件调用：可能释放别人 init 的 netif。修复：加 `s_netif_inited` 标志，仅自建时 deinit。

### 修复（超时卡死 bug）
- `app_main.c` `on_wifi_done` 的 `xQueueSend(..., 0)` 零等待投递，队列瞬满时事件丢失；`portal_done` 的 `s_closing` 守卫又阻止重试，导致永久卡在 `ST_WIFI_CONFIG`，定时器继续跑每秒打印噪音。修复：改为 5 次重试投递（每次 10ms）+ 诊断日志。
- `wifi_portal.c` `shutdown_check_cb` 日志在 `portal_done` 幂等检查之前打印，导致每秒重复打印"到期"噪音。修复：加 `s_closing` 守卫，收尾后不再重复打印。
- `wifi_portal.c` `portal_done` 加链路诊断日志，确认 `done_cb` 调用与 `s_done_cb` 有效性。

### 修复（收尾流程逻辑漏洞，真机验证发现）
- `wifi_portal.c` `s_closing` 语义冲突导致"保存并关闭 WiFi"后 WiFi 永不关闭：`h_close_wifi` 设 `s_closing=true` 表示"5s 收尾窗口"，但 `portal_done` 和 `shutdown_check_cb` 都用 `s_closing` 做幂等守卫，语义冲突导致 `portal_done` 永不执行。修复：引入独立 `s_done_called` 标志做 `portal_done` 幂等，`s_closing` 仅表示"收尾窗口已启动/已结束"，两者解耦。
- `wifi_portal.c` `shutdown_check_cb` 守卫误用 `s_closing`：上一轮止噪修复用 `s_closing` 守卫，但也误杀了收尾窗口到期触发 `portal_done` 的能力。修复：改用 `s_done_called` 守卫，`s_closing` 状态下仍检查 deadline。
- `wifi_portal.c` `wifi_portal_start` 失败路径卡死状态机：`start_httpd`/`esp_timer_create`/`esp_timer_start_periodic` 任一失败直接 return，`APP_EVT_WIFI_DONE` 永不投递，状态机卡 `ST_WIFI_CONFIG`。修复：三处失败路径都调 `portal_done()` 触发 done_cb，状态机走 `radio_ctrl_exit_wifi` 幂等清理。
- `radio_ctrl.c` `wifi_portal_start` 失败注释过时：原注释说"等 APP_EVT_WIFI_DONE"，但该事件原实现不会来。修复：注释更新为"portal_done 已投递事件"。

### 改进（按钮诊断）
- `button.c` `post` 函数加按钮事件诊断日志，确认 ISR→button_task→app_queue 链路通畅。

### 改进（规则同步）
- `wifi-ble-mutex.md` 改名为"WiFi/BLE 射频共用规则"，更新 WB-MUTEX-1~8 条款，新增失败兜底降级路径。
- `ai-challenge.md` 硬件约束冲突条款更新为支持共存；操作权限 Deny 项由"BLE+WiFi 共存"改为"绕过 radio_ctrl 直接调 esp_wifi_*"。
- `coding-style.md` 禁止事项更新为"禁止绕过 radio_ctrl 直接调用 esp_wifi_*"。
- `best-practices.md` WiFi 健壮性、架构一致性、配网链路图同步更新。
- `README.md` 配网说明、LED 灯效表更新为共存方案。

### 测试报告
- `idf.py build`：0 error，固件大小 0xf70a0 字节（约 1MB），分区剩余 45%。
- host 单测：918 通过 0 失败。
- 真机测试：BLE 连接稳定（堆 180KB），网页保存实时生效，device_name 刷新验证通过。

## [3.1.2] - 2026-06-26

### 修复
- 配网页面表单值丢失：用户从首页切换到"更多配置"再返回后，首页显示的功率/踏频/心率/模式恢复为旧值，最终保存到 NVS 的也是错误默认值。根因有二：
  1. 浏览器缓存了配网首页 HTML，返回时显示缓存版本而非服务端最新状态。修复：首页响应添加 `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`。
  2. "更多配置"页隐藏表单只包含 `device_name`/`profile_*` 字段，缺少 `mode`/`power`/`cadence`/`heartrate`。用户点"应用并回首页"提交到 `/draft` 时这四项未回传，`apply_form_fields` 无法恢复之前选择的值。修复：补全隐藏字段并新增 `mode_to_id()` 将整数模式映射为表单字符串。

### 改进（规则/记忆）
- 新增 `WIFI-28`/`WIFI-29` 规则：动态 HTML 必须禁缓存；多页表单每页隐藏字段必须覆盖全部可变字段。
- 踩坑记忆补充两条 WARNING：浏览器缓存与多页表单隐藏字段完整性。

### 测试报告
- `idf.py build`：0 error。
- 真机烧录 + 串口确认：固件 `v3.1.2`，BLE 五服务启动正常。
- Host 单测：581 通过，0 失败。

### 测试工具（沿用上版）
- `scripts/tools/quality_gate.py` 过时项修正：
  - 项目路径硬编码 `/Users/bytedance/...` 改为按脚本位置自动推导，跨机器可用。
  - IDF 激活从硬编码 `~/esp/esp-idf-v5.5.4` 改为默认 `/home/mengen1014/work/esp32-power/esp-idf`，并增加 `idf.py --version` 探测，已激活则不重复 source。
  - 子进程由 `/bin/sh` 改为显式 `bash -c`，修复 IDF `export.sh` bash 语法在 dash 下静默失败。
  - 编译判定由文本匹配 `Project build complete` 改为 `rc==0 且输出含 build complete 或 write_flash`，避免 `tail` 截断误判。
  - Host 单测判定增加 `None` 保护，原 `assertions.group(0)` 在输出异常时崩溃。
  - 必备资产清单同步实际目录。

## [3.1.1] - 2026-06-16

### 修复
- 板型自动检测误判：原用 GPIO12 电平判断，合宙通用板 GPIO12 接 LED 电路被内部下拉淹没，导致误判为 M5Stamp C3 走 SK6812 驱动致 LED 不亮。改用 GPIO3 检测（M5Stamp 按钮外部上拉读高，通用板悬空内部下拉读低），逻辑更可靠。
- 配网提交表单报 "Header fields are too long"（HTTP 431）：手机浏览器请求头超过默认 1024 字节，`CONFIG_HTTPD_MAX_REQ_HDR_LEN` 由 1024 提升到 2048。
- 配网首页表单跳转"更多配置"再返回后新填数值丢失：首页"更多配置"链接改为先把当前表单经 `/draft` 暂存到内存引擎再跳转；`/draft` 草稿保存扩展为也接受 `mode`/`power`/`cadence`/`heartrate`，返回首页时正确回显。

### 改进
- SoftAP 并发连接数 `max_connection` 由 3 降为 2，降低配网期内存峰值。
- 板型差异收敛为描述表：`board_detect.c` 用 `s_board_desc[]` 集中管理各板型的按钮/LED 引脚、LED 驱动类型与固件包名；新增 `led_drv_t` 驱动类型枚举，`led.c` 改为按驱动类型分发；新增板型只需追加枚举与一行描述，无需改动 led/button 等调用方。
- 新增编译期板型选择与双板型构建脚本（`scripts/build_all.sh`）。

### 文档同步
- 修正源码头注释与日志中残留的 ESP-IDF 版本号 v5.5.1 → v5.5.4（`app_main.c`/`button.h`/`wifi_portal.h`/`radio_ctrl.h`/`app_state.h`/`app_events.h`/`led.h`/`sdkconfig.defaults`）。
- 修正 `wifi_portal.c` `recv_body` 注释请求体上限 2048 → 4096，与代码一致。
- 同步 `docs/dev/01-technical-reference.md` 中 `max_connection` 3 → 2。
- 新增 `.clangd` 配置适配 RISC-V 工具链，消除 IDE 伪报错。

### 测试报告
- host 单测：581 通过，0 失败。
- 双板编译（`scripts/build_all.sh`）：generic-c3 / m5stamp-c3 均成功，app 分区 44% free。
- 真机测试：板型检测正确（generic-c3 GPIO3=0），BLE 五服务齐全，FTMS ERG 收敛正常，堆内存稳定 ~171KB 无泄漏。

## [3.1.0] - 2026-06-14

### 新增
- M5Stamp C3 开发板适配：运行时自动检测板型（GPIO12 电平判断），无需手动配置。
- SK6812 RGB LED 驱动（RMT bytes encoder）：M5Stamp C3 使用 GPIO2 驱动板载 RGB LED，颜色映射为蓝色（广播）/ 绿色（连接）/ 黄色（确认）。
- 板型检测模块 `board_detect.c/h`：启动时自动识别通用板或 M5Stamp C3，动态切换 LED/按钮引脚。

### 修复
- 配网页面模式切换失效：`syncMode()` 函数多余闭合花括号导致 JS 语法错误，整个 script 块无法执行。

### 测试报告
- `idf.py build`：0 error。
- 真机串口确认：板型检测正确（M5Stamp C3），SK6812 LED 正常闪烁，BLE 广播/连接/FTMS ERG 正常。
- 空闲堆：173KB（> 80KB 阈值）。
- 配网页面模式切换：已修复，三段切换正常。

## [3.0.0] - 2026-06-13

### 新增（阶段6 稳定性）
- Task WDT 覆盖：`app_main` 主循环与 `led_task` 订阅看门狗并周期喂狗；启用 `CONFIG_ESP_TASK_WDT_CHECK_IDLE_TASK_CPU0` 监控 IDLE 任务。
- 低内存监控：心跳日志按 `HEAP_WARN_BYTES`(40KB) / `HEAP_CRIT_BYTES`(20KB) 分级告警。
- Coredump：新增 `coredump` 分区（64KB @ 0x1d0000），ELF 格式写 flash + CRC32 校验。

### 新增（阶段5 WiFi 配网）
- `radio_ctrl`：唯一 BLE/WiFi 射频开关，方案 A 软切换（停 BLE → 释放射频 → 启 WiFi AP → 超时/保存后 `esp_restart()` 恢复 BLE）。
- `wifi_portal`：SoftAP + esp_http_server 配网门户，移植旧版完整 UI（iOS 三卡 + 训练区间染色 + 动态碎片页）；11 路由含 `/` `/config` `/success` `/more` `/draft` `/ui/module` `/closing` `/time` `/renew` `/mem_stats` `/favicon.ico`。
- 配网表单可改：功率/踏频/心率/模式/体重/FTP/阈值心率/配速机器人/设备名。
- `/success` 直访守卫（未提交配置 302 回首页）、`/favicon.ico` 返回 204、`/mem_stats` 返回堆内存 JSON。
- 测试脚本 `tests/stage5_portal_test.py`：HTTP 路由只读自测。

### 改进（测试脚本）
- `tests/ble_selftest.py`：补充 DIS 设备信息读取校验（厂商 `BikePower` / 型号 `ESP32-C3` / 固件 `3.0.0`），纳入总判定，与"五服务齐全"声明一致。

### 新增（阶段4 配置持久化）
- 领域层 `config_store`：配置 schema（defaults/validate/migrate），`CONFIG_VERSION=4`。
- `nvs_store`：NVS namespace `bikepower`，10 短 key 含 `devname`，脏标记周期落盘。

### 新增（阶段0-3 基线）
- 工程骨架（CMake/分区/sdkconfig）。
- NimBLE 五服务：CPS/HRS/CSC/FTMS/DIS + FTMS 控制点 ERG。
- 纯 C 领域层：功率引擎/心率模型/用户配置（host 单测可跑）。
- GPIO9 中断按钮 + GPIO12 LED 任务 + 7 态状态机。

### 测试报告
- host 单测（`test/test_domain`）：573 断言全过。
- `idf.py build`：通过，`bikepower-c.bin` 约 0xfd9a0 bytes，应用分区 43% free。
- 分区表核验：`coredump` 64K @ 0x1d0000 已写入。
- 真机老化、配网全链路、物理按钮/LED：待人工确认（见 [PROGRESS.md](PROGRESS.md)）。

### 已知限制
- ESP-IDF v5.5.4（已从 v5.5.1 升级，修复 NimBLE 断连问题）。
- WiFi/BLE 射频互斥，配网前必停 BLE。
- 发版前需将日志级别改为 `CONFIG_LOG_DEFAULT_LEVEL_WARN`。
