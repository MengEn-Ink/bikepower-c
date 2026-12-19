# Pages 首页视频演示与网页端复核

日期：2026-12-18

范围：`tools/web/` Pages 静态站、离线手机手册、本地预览服务、Pages 站点构建与浏览器回归；不修改固件、BLE、NVS、配网门户和版本号。

## 背景

用户要求把 BikePower C 使用说明视频接入 Pages 首页并居中展示，同时对整个网页端重新审核、优化后发布上线。

## 本轮改动

### 首页视频演示

- 新增同源视频资源 `tools/web/usage-demo.mp4`（约 67.5 秒，初始 1080p，后压至 1280×720 / 30 fps / H.264 + AAC，约 3.0 MB，火山引擎豆包语音 Doubao TTS 3.0 · 云舟 3.0）和 1280×720 封面 `tools/web/usage-demo-poster.jpg`。
- 桌面首页改为居中主视觉：保留唯一主操作“打开固件刷写”，增加次要入口“观看使用演示”，最新固件状态改为紧凑横条。
- 首页新增居中 16:9 视频区，使用 `preload="none"` 与本地封面，不把约 3.0 MB 视频纳入首屏加载；中央播放覆盖层与原生 `controls` 并存。
- 视频下方提供 4 个章节按钮，可跳到上电连接（8.75 s）、按钮调功（19.2 s）、长按配网（30.5 s）、手机保存（41.8 s），播放时同步高亮当前章节。
- 移动端只读引导页增加“视频演示”导航与同源视频区；页头补 GitHub 仓库图标入口；离线手机手册同步生成，并把视频路径改写为 `../../tools/web/...`。
- 手册页头与第 3 章“按钮日常操作”增加视频演示入口，用户可从文字手册直接回到首页视频区。

### 网页端复核与优化

- 更新页面 `title`、`description`、Open Graph 与 Twitter 卡片，补 `og:image` / `twitter:image`，社交分享使用 `summary_large_image`。
- 本地预览服务 `serve_ble_monitor.py` 增加 HTTP Range 支持（`206`、`Content-Range`、`Accept-Ranges`），视频拖动与章节跳转在本地预览和线上行为一致。
- 首页与移动端使用说明去除标题负字距，统一 9px 圆角、44px 触控目标、亮暗主题对比度和“单主操作”金色预算。
- 保持 900px 边界：900px 及以上为桌面工具台与居中首页，低于 900px 为只读移动引导页；全部宽度无横向溢出。
- 未连接隐藏全部 BLE 导航、工具页与状态栏；首页仍只保留固件刷写、视频演示与功能介绍，不引入 FAQ 或工具卡。

## 验证

- `npm test --prefix tests/web-flash`：96 项 Node 测试全部 PASS。
- `npm run browser --prefix tests/web-flash`：20 个浏览器入口全部 PASS（含 320–1600px、亮暗主题、首页视频区、移动端视频区、手册入口、无横向溢出）。
- `python3 tests/check_ble_monitor.py`：PASS；`python3 tests/test_prepare_web_flash_site.py`：17 项 OK。
- `python3 scripts/tools/sync_user_docs.py --check`：离线手机手册与 Pages 来源一致。
- `python3 scripts/tools/badcase_gate.py`：PASS 0 错误。
- 实际 Chrome 复核：视频可播放，覆盖层播放后隐藏，章节跳转至 31.4 s 并高亮“03 长按配网”，手册视频入口可返回首页视频区。
- 视频规格：约 67.5 秒，1280×720，30 fps，H.264 High L4.0 `yuv420p` + AAC-LC 48 kHz 单声道；响度 -16.5 LUFS，真峰值 -1.0 dBFS；`moov` 位于 `mdat` 前。

## 二次细节优化（2026-12-18）

- 首页内容统一到 1080px 内容轴：视频、章节条、平台条与功能卡片左右边界一致；收紧 hero 字号与上下间距，首屏更早看到视频。
- 固件状态条移除无实际含义的进度线，改为金色状态点与版本信息；平台条、能力标签和功能卡片加强边框与底色层级，提升亮暗主题的清晰度与辨识度。
- 视频初始隐藏原生控制条，只显示封面与中央播放按钮；点击画面任意处或播放按钮后显示原生 `controls`，播放结束或回到开头时重新显示播放覆盖层。
- 900–1100px 未连接首页保持 72px 单行导航；连接后展开 BLE 工具导航时才切为两行，并同步 `--site-head`，避免手册 sticky 与锚点偏移。
- 移动端导航芯片 360px 起单行 5 列，320px 切两列且末项通栏；去除首页、移动引导与相关标题的负字距。
- 复核：1440/1024/900/390/360/320px 亮暗主题无横向溢出，首页视频/平台条/功能卡片中心与宽度完全对齐；实际 Chrome 验证播放、章节跳转与结束重播。

## 审美升级（2026-12-18）

用户要求进一步提高页面审美。本轮不改变信息架构、渐进披露、视频交互与 900px 边界，把页面统一为“暖纸色技术手册 + 墨黑 + 琥珀金”的编辑式视觉系统。

- 主题与层级：亮色画框改为 `#e8e3d8`、纸面 `#fbfaf7`、次级面板 `#f4f0e7`、边线 `#d9d1c2`，暗色保留墨黑与暖白层级；新增移动端电脑交接卡的深墨令牌。顶栏改为品牌方章、下划线激活态、统一 44px 方形工具按钮与 GitHub 入口。
- 首页主视觉：加入大号品牌水印、硬件规格细线栏、`BikePower C` 字标与“固件刷写与功能介绍”副标题；收紧纵向节奏，1440×1000 下视频区从约 512px 开始，首屏可见大半视频；保留唯一实心金主按钮与带金色左缘的固件状态条。
- 视频区：16:9 画面与深色元信息条连成一体，放大金色播放覆盖层；4 个章节改为同一分段轨道，激活态使用金色薄底与底部金线；移动端同步元信息条与 2×2 章节轨道。
- 平台与功能区：平台条改为结构化矩阵（标题行、四平台细线网格、协议与接口分组、说明行），1100px 以下折叠为上下两段；功能区改为左侧编辑式引言与右侧 2×2 细线卡片，补编号、统一线性图标与元信息栏。
- 移动端：页头压缩至 60px，增加开源 / BLE 规格眉题；平台卡片改 2×2 / 4×1 细线网格；目录改 5 列分段条（≤359px 切 2 列且末项通栏）；章节标题使用计数器编号与分隔线；能力区、使用场景、操作步骤和基本信息统一编号与细线层级；电脑端指引改为深墨交接卡。
- 测试同步：`tests/test_pages_layout_browser.cjs` 补品牌字标、副标题、水印、规格条、视频元信息、平台矩阵与功能图标断言；`tests/check_ble_monitor.py` 更新暖纸令牌与结构门禁；离线手机手册由 `sync_user_docs.py` 重新生成。

### 复核

- 1440/1024/900/390/360/320px 亮暗主题实拍无横向溢出、无文字裁切；桌面视频、平台条与功能网格保持 1080px 内容轴对齐，900–1100px 未连接首页保持单行导航。
- 实际 Chrome 验证桌面与移动端视频播放、播放后原生 `controls` 出现、章节跳转至 30.5 s 并高亮“03 长按配网”、主题切换与移动端 GitHub 入口。
- `npm test --prefix tests/web-flash`：96 项 PASS；`npm run browser --prefix tests/web-flash`：20 个入口 PASS；`python3 tests/check_ble_monitor.py`、`test_prepare_web_flash_site.py`（17 项）、离线手册同步、Badcase、配置一致性（302 通过）与 Markdown 链接（103 文档）全部通过。

## 文案复核与去时长化（2026-12-18）

用户反馈“67 秒”属于不必要的时长信息，要求去掉并重新审核网站文案话术。

- 去时长化：首页、移动引导、视频元信息条、视频 aria-label、手册视频入口与分享 meta 全部移除“67 秒 / 67 SEC”；统一使用“使用演示”“观看演示”等自然表达，保留视频章节时间点作为播放导航。
- 话术统一：首页按钮统一为“观看演示”，功能区元信息由 `04 MODES` 改为 `04 FEATURES`；移动端“你可以这样使用”改为“常见使用场景”，“排查骑行端适配”改为“排查蓝牙适配差异”，“电脑端功能”改为“电脑端工具”；平台免责声明改为“与各平台无官方认证或合作关系”。
- 事实口径修正：桥接校正统一为“固定偏移 / 比例 / 不校正”，不再写“固定瓦数”；真实桥接等待状态统一为“保持 0 W，持续定向重连”，不再写“60 秒恢复失败后模拟”；手册明确当前开发板支持两个下游连接，仅在 FTMS 控制、配置或切换服务表时建议保留一个操作端；刷写手册七步流程与页面实际按钮“下载并准备固件”“开始刷写（选择串口）”对齐。
- 同步：`tools/web/operation-demos.js` 安装与真实功率指导同步话术，控制权交接演示改为“控制权”语义；`tools/web/device-status.js` 与 `docs/user/01-quickstart.md` 同步下游连接说明；离线手机手册重新生成。
- 门禁：`tests/check_ble_monitor.py` 增加“无 67 秒文案”“无固定瓦数 / 回退模拟 / 单下游旧口径 / 连接串口并刷写旧按钮名”检查；`test_pages_layout_browser.cjs`、`test_pages_platforms_browser.cjs` 同步新文案断言。

### 复核

- `npm test --prefix tests/web-flash`：96 项 PASS；`npm run browser --prefix tests/web-flash`：20 个入口 PASS。
- `python3 tests/check_ble_monitor.py`、`test_prepare_web_flash_site.py`（17 项）、离线手册同步、Badcase、配置一致性、Markdown 链接与 docs 门禁全部通过。
- 实际 Chrome 复核：首页、移动端与离线手册不再出现“67 秒 / 67 SEC”，视频播放、章节跳转、主题切换和平台入口正常。

## 主题自适应演示视频（2026-12-18）

用户确认按推荐方案实现“双视频 + 主题联动”，并要求视频区与页面主题统一。

- 亮色视频：新增 `tools/web/usage-demo-light.mp4`（约 67.5 秒，1280×720 / 30 fps / H.264 + AAC，约 2.9 MB）和 `tools/web/usage-demo-poster-light.jpg`（1280×720，96 KB）。复用原配音与四章节时间点（8.75 / 19.2 / 30.5 / 41.8 s），画面按网站暖纸亮色主题重绘；暗色版继续使用 `usage-demo.mp4` 与 `usage-demo-poster.jpg`。
- 页面联动：`ble-monitor.html` 为两处视频声明 `data-src-dark/light` 与 `data-poster-dark/light`，并增加 `--video-poster`、`--video-chrome-*` 令牌；`pages-experience.css` 使封面、元信息条与边框随主题统一；`pages-experience.js` 通过 `MutationObserver` 监听 `data-theme`，初始化时选择对应视频与封面，切换主题时同步换源。
- 播放中切换：未播放时直接换源；已加载或播放时保存 `currentTime`、暂停状态与 `controls`，换源并恢复时间后继续播放；视频资源就绪前以主题封面占位，避免错误封面闪烁；`preload="none"` 保持首屏不下载，播放前不请求视频。
- 移动与离线：移动端只读引导页、离线手机手册同步双视频/双封面路径；`sync_user_docs.py` 同时改写 HTML 与内嵌 CSS 中的视频/封面相对路径。
- 测试：`check_ble_monitor.py` 增加双视频/双封面与主题令牌门禁；`test_prepare_web_flash_site.py` 校验四个资源随 Pages 打包；`test_pages_layout_browser.cjs`、`test_pages_experience_browser.cjs`、`test_pages_operation_demos_browser.cjs` 覆盖主题换源、封面同步与离线路径。

### 复核

- 亮/暗视频均为约 67.5 秒、1280×720、30 fps、H.264 + AAC，四章节时间点一致；暗色约 3.0 MB（372 kbps），亮色约 2.9 MB（366 kbps）。
- 实际 Chrome 验证：亮色主题加载亮色视频与封面，暗色主题加载暗色版；播放中切换主题后当前时间保留并继续播放，原生 `controls` 保持；章节跳转、移动端切换与离线手册路径正常。
- `npm test --prefix tests/web-flash`：96 项 PASS；`npm run browser --prefix tests/web-flash`：20 个入口 PASS；站点生成 17 项、BLE 门禁、离线同步、Badcase、配置一致性、Markdown 与 docs 门禁全部通过。

## 全宽柔和视觉与连接态修复（2026-12-18）

用户反馈连接蓝牙后顶栏遥测指标与导航、GitHub 图标重叠，同时要求网页全屏显示、去除两侧空白，并替换过于生硬的线条。本轮保持最简首页、未连接隐藏 BLE 工具、900px 移动只读边界、主题自适应视频与既有刷写流程不变。

- 遥测布局：`tools/web/device-status.js` 将 `#telemetry-bar` 从 `.masthead-right` 移到 `.masthead` 之后，作为顶栏下方的独立状态带；`tools/web/device-status.css` 将三项指标改为圆角软卡片，桌面居中横排、移动设备状态页在 56px 顶栏下三列排列，无遥测样本时继续完全隐藏。900–1100px 顶栏压缩帮助标签与连接胶囊副文案，保持单行导航，不再与右侧工具争抢空间。
- 全宽处理：`tools/web/pages-experience.css` 将桌面 `.wrap` 改为 `width:100%;max-width:none;margin:0;border:0`，`html`、`body` 与主面板统一背景，`ide-dock` / `ide-status` 全宽贴边；`--site-width` 与 `--home-width` 提升至 1440px，首页视频区单独限制在 1180px 居中，平台条与功能区充分利用宽屏空间。
- 柔和分隔：亮暗主题新增低对比度透明 `--line` / `--line-soft` / `--line-strong` 与 `--surface-hairline` / `--surface-shadow-soft` / `--surface-shadow`；顶栏、按钮、规格条、固件状态条、视频元信息条、视频章节、平台条、功能卡片、Swap 刷写页、手册章节、实时监控、通知检查器、健康检查、设备状态与移动引导统一使用圆角表面、间距层级和轻阴影，减少大面积 1px 实线网格。
- 回归门禁：`tests/test_device_status_browser.cjs` 断言遥测带位于顶栏之后、全宽且不与导航和右侧工具重叠；`tests/test_pages_layout_browser.cjs` 断言主面板铺满视口、无左右边框、页面与主面板同色、宽屏内容宽度提升以及柔和表面令牌；`tests/check_ble_monitor.py` 增加全宽与遥测带静态检查；`scripts/tools/sync_user_docs.py` 重新生成离线手机手册。
- 细节续优化：刷写页 `progress` 使用 `appearance:none` 自定义空轨道，未下载时不再显示浏览器默认深色满格条，下载/校验/就绪分别使用金色或绿色填充；比对页折叠项、采集卡片与差异概览统一为圆角软表面，移除剩余硬底边线；`test_pages_layout_browser.cjs` 与 `test_pages_capture_browser.cjs` 补样式断言，`check_ble_monitor.py` 增加静态门禁。
- 真机验证（原自动化脚本已随仓库精简移除）：在 `generic-c3` / 固件 `4.5.3` 上完成两轮只读遥测连接，每轮 32 条通知、8 个完整快照；空闲堆最低 130624 / 130724 B，CPU 峰值 3.52% / 3.44%，RSSI -29 / -30 dBm，uptime 推进、退订与重连均通过。本轮未执行刷写，避免覆盖 NVS 配置。
- 复核结果：96 项 Node 测试、20 个浏览器入口、17 项站点生成测试、BLE 监控静态门禁、离线手机手册同步、Badcase 0、配置一致性 302/0、Markdown 103 文档 0 错误与 docs 门禁 80 PASS / 2 WARN / 0 FAIL 全部通过；1440/1600px 亮暗首页、900px 连接态、390px 移动引导与设备状态页实拍无横向溢出。

## CSS 深度清理与视频响应优化（2026-12-18）

用户要求执行 C 方案深度清理 Pages 样式，并解决视频加载慢、播放卡顿、缓冲无反馈与主题换源响应慢的问题。本轮不修改固件、BLE、NVS、配网门户与版本号。

- CSS 清理：`tools/web/pages-experience.css` 去除历史 `.button-demo` 旧教学样式、无效选择器与重复覆盖声明，并把 80 组同选择器基础规则合并为单一最终声明；文件从 859 行 / 76,151 字节降到 674 行 / 61,985 字节（规则块 829→644，声明 2,771→2,283，体积约 -18.6%）。清理前后在 320/359/360/390/600/700/768/899/900/1024/1100/1240/1280/1440/1600px、亮暗主题、桌面全部模式与移动引导下对比计算样式 0 差异，关键截图 0 像素差异。
- 视频编码：两份视频从原始 1080p 源重新压为 1280×720 / 30 fps / H.264 High L4.0 `yuv420p` / CRF 25 / GOP 60，AAC-LC 80 kbps 单声道 48 kHz，并启用 `-movflags +faststart`。暗色 3,142,671 字节（372 kbps）、亮色 3,087,611 字节（366 kbps），较原 5.9 MB / 5.8 MB 各下降约 47%；音频用 `pan + loudnorm` 避免单声道降混削波，实测 -16.5 LUFS / 真峰值 -1.0 dBFS；`moov` 均位于 `mdat` 前。
- 按需预热：页面初始保持 `preload="none"`，首屏不请求视频；桌面悬停先取 metadata，停留 140 ms 后升级为 auto 预热，键盘聚焦、按下、触摸和点击播放会立即升级预热。保存主题意图，切换主题后只预热当前主题源，不下载另一份视频。
- 播放反馈：视频区增加可访问的 `role="status"` 状态层与旋转指示，播放等待显示“正在加载视频…”，播放中 `waiting/stalled` 显示“正在缓冲…”，`playing/canplay` 清除；`play()` Promise 分类处理 `AbortError`、`NotAllowedError` 与加载失败，失败时恢复封面与播放按钮，点击可重试。
- 换源与章节：播放中切换主题时保留 `currentTime`、播放状态、`controls` 与 `playbackRate`，等待 `loadedmetadata → seek → seeked` 后恢复播放，期间用目标主题封面占位；章节跳转等待 metadata 与 `seeked` 后再播放，避免先播旧位置。
- 回归门禁：新增 `tests/test_pages_video_browser.cjs`，以真实 HTTP Range 分段验证首屏不请求、悬停/触摸预热、播放、缓冲提示、播放中换源保进度、章节跳转与移动端播放；`tests/check_ble_monitor.py` 增加 4 MB 上限、faststart、状态节点、预热与缓冲层静态检查；`tests/web-flash/package.json` 浏览器入口增至 21 个；离线手机手册同步重新生成。

### 复核

- `npm test --prefix tests/web-flash`：96 项 PASS；`npm run browser --prefix tests/web-flash`：21 个入口全部 PASS（含新增视频 Range E2E）。
- `python3 tests/check_ble_monitor.py`、`python3 tests/test_prepare_web_flash_site.py`（17 项）、`python3 scripts/tools/sync_user_docs.py --check`、Badcase、Markdown 链接、配置一致性（302/0）与 docs 门禁全部通过。
- Chrome for Testing（无头 Chromium）复核：首屏无视频请求；悬停后 metadata 就绪，点击可播放；缓冲提示正常出现与清除；播放中切主题保留进度并继续；章节跳转与移动端触摸预热正常；两份视频完整解码通过。

## 真板演示视频与播放按钮状态机（2026-12-18）

用户反馈主题异常切换时黄色播放按钮可能停留在画面上遮挡视频，视频里的开发板与按钮区域过小不直观，要求换成原始蓝色 PCB 开发板、明确 BOOT 按钮操作与 RST 重启按钮、手机连接热点后配置页自动弹出，并去掉“调功”等缩写文案。本轮只改 Pages 文案、视频资产与播放状态机，不修改固件行为。

- 播放覆盖层：`tools/web/pages-experience.js` 以 `overlayVisible()` + `syncOverlay()` 统一推导黄色按钮显隐：换源中、等待起播、正在播放时一律隐藏；`AbortError`、`NotAllowedError` 与加载失败分别处理；`pause` / `seeked` 等事件不再各自调用 `setOverlay(true)`。主题换源开始即给视频框加 `is-switching`，`tools/web/pages-experience.css` 同步 `display:none` 隐藏播放按钮并显示进度光标。旧逻辑在换源后迟到的 `pause` 事件（进度 < 0.1 s）会把黄色按钮放回正在播放的画面，已复现并修复。
- 视频重制：`usage-demo-template.html` 保留深色 PCB 示意板并重绘质感（金属渐变按钮帽、金色焊盘、丝印 RST / BOOT、LED 光晕与 USB-C 插头动画），板后加柔光舞台底板；板子放大到约 245 px 宽并收紧取景，按钮两章新增 210 px BOOT 按钮放大框并高亮按压，底部图例写明“BOOT 调整功率 / RST 重启设备”。
- 文案与旁白：统一“通电连接 / 按钮调整功率 / 长按开启热点 / 手机设置保存”四步叫法，去掉“调功”“操作键”“复位键”等缩写与旧称；手机章节改为连接热点后配置页自动弹出，只有未弹出时才提示手动输入 `192.168.4.1`。六段旁白用豆包 TTS 3.0 · 云舟 3.0（语速 1.5）重配，按 0 / 8.75 / 19.2 / 30.5 / 41.8 / 59.3 s 时间轴混音，-15.9 LUFS / 真峰值 -1.4 dBFS。
- 视频规格：1280×720 / 30 fps / H.264 High L4.0 `yuv420p` / CRF 27 / GOP 60，AAC-LC 80 kbps 单声道 48 kHz，`+faststart`；暗色 3,444,587 字节、亮色 3,457,245 字节；封面 `usage-demo-poster.jpg` / `usage-demo-poster-light.jpg` 取自新片第 3 秒。
- 页面文案：`ble-monitor.html`、`operation-demos.js`、`pages-experience.js`、`README.md`、`docs/user/01-quickstart.md`、`docs/user/02-user-manual.md` 同步新叫法与自动弹窗流程；操作演示板图标注改为“BOOT 按钮 / RST 重启 / USB-C 供电”。
- 回归门禁：`tests/test_pages_video_browser.cjs` 新增“播放中换源 + 换源期间 pause/seeked + 连续快速切主题 + 进度接近 0 换源后迟到 pause”回归（旧代码实测会把黄色按钮显示在播放中的画面上）；`tests/test_pages_experience.cjs` 与 `tests/test_pages_operation_demos.cjs` 增加“不使用调功缩写、统一 BOOT 按钮”断言；`tests/check_ble_monitor.py` 增加 `is-switching`、`syncOverlay` 与文案门禁；`docs/user/04-mobile-guide.html` 由 `sync_user_docs.py` 重新生成。

## AI Hero 主题深化与任务导航（2026-12-20）

用户确认按 AI Hero 站点对照建议继续优化主题设计、色彩搭配与前端审美，并在核对后发布。本轮只改 Pages 静态站、离线手册、设备配网门户配色与测试文档，不修改固件行为、BLE/NVS/配网逻辑与版本号。

- 主题令牌：`tools/web/ble-monitor.html` 暗色补 `--band:#0e0d0c`、`--accent-panel:#1d1a11`、`--accent-line:rgba(245,196,81,.35)`、`--ring:rgba(245,196,81,.38)`；亮色补 `--band:#f4f0e7`、`--accent-panel:#f6eed9`、`--accent-line:rgba(122,84,0,.30)`、`--ring:rgba(23,21,18,.38)`；焦点环改为按主题取色（亮色墨色、暗色金色），并修正 `THEME_META.light` 为 `#fbfaf7`。
- 首页信息架构：视频区之后新增“你现在想做什么？”任务导航分段（USB 刷写 / BLE 实时监控 / BLE 设备比对 / 手机配网 / 完整手册），沿用 AI Hero 的任务入口与行尾箭头交互；BLE 任务在未连接时先打开连接门并把目标写入 `pendingBleMode`，连接成功直达对应工具；手机配网任务直达手册第 5 章。
- 分段节奏与平面卡片：平台条与任务区改为整幅 `--band` 分段带（1px 细线分隔，不再套大圆角卡片）；功能卡片收平为 1px 边框 + 12px 圆角、无默认阴影，hover 才抬升并显示金色描边；视频章节、固件状态条、平台卡片同步收平；区块 H2 提升到 `clamp(32px,3.2vw,42px)`，功能区引言标题 `clamp(32px,3vw,40px)` 并平衡换行。
- 页脚与主题：首页新增四栏站点地图（工具 / 文档 / 固件 / 项目）与底栏“跟随系统主题”，复用现有 `followSystemTheme()`。
- 离线手册与门户：离线手册同步 `.mg-about` 16px/1.9、场景与步骤正文 14.5px、inline code 边框与章节间金色折线分隔；`main/web/app.css` 将配网页中性表面从冷灰调整为暖纸 / 暖黑（`#f4f0e7` / `#0b0b0b` / `#100f0e` / `#171614` / `#1e1c19`），`--brand` 对齐 `#7a5400` / `#f5c451`，保留系统字体、语义色与全部交互行为。
- 回归门禁：`tests/test_pages_layout_browser.cjs` 改断言分段带、平面卡片、5 个任务入口、4 栏页脚及任务跳转 / 连接门；`tests/check_ble_monitor.py` 增加新令牌与结构检查；`scripts/tools/build_phone_demo.py` 与 `sync_user_docs.py` 重新生成手机演示来源和离线手册。

### 复核

- `npm test --prefix tests/web-flash`：92 项 PASS；`npm run browser --prefix tests/web-flash`：21 个入口全部 PASS。
- `python3 tests/check_ble_monitor.py`、`python3 scripts/tools/quality_gate.py --level docs`（53 PASS / 2 WARN / 0 FAIL）、Badcase 0、离线手册同步与手机演示来源同步全部通过。
- 1440px 亮暗主题实拍：任务导航、分段带、平面卡片与四栏页脚无横向溢出；390px 离线手册无溢出；门户双主题四宽对比度回归通过。

## 发布

提交并推送 `main` 后，由 CI 通过触发 `Deploy BLE Monitor and Web Flasher` 工作流部署 GitHub Pages；上线后复核首页、视频 Range 响应、封面与手机端引导页。
