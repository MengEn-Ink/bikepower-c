# Pages AI Hero 主题与体验完善

日期：2026-12-17

范围：`tools/web/` Pages 静态站、离线手机手册与部署工作流；不修改固件、BLE、NVS、配网门户与版本号。

## 背景

线上 Pages 在 2026-11-08 改版后偏向轻导航落地页，与 `dev-aihero-theme` 技能定义的“墨色承载信息，金色只标记下一步”出现偏差：连接门行为与文案不一致、同屏多个实心金按钮、短屏底部面板挤压监控页、手册左目录被折叠、圆角/阴影/渐变漂移、`--faint` 对比度不足、MyWhoosh 标识 151 KB、手机演示源码首屏全量加载等。

## 本轮修改

### 连接门与无障碍

- `gateReturnMode` 在打开连接门时按当前模式确定：手册页连接成功后进入使用手册，并按勾选状态启动 6 步导览（已完成过导览时不重复）；深链到工具页则返回原工具页。
- 连接门打开时对背景设置 `inert`，Tab/Shift+Tab 在门内循环，关闭或连接完成后恢复焦点；飞入动画结束后重新显示倒计时卡片，`立即进入 →` 可点击。
- 同步 `GATE_COPY` 的“正在打开使用手册 / 正在返回工具页”文案。

### 金色预算与主题骨架

- 设备比对按步骤只高亮一个 primary（第三方 → 开发板 → 分析）；章节演示、身份模板、复测交接与新手引导降级为描边。
- 桌面 ≥1240px 恢复 264px sticky 左目录（含阅读进度）与内容双栏；<1240px 使用折叠详细目录，克隆目录与左侧目录同步高亮。
- 桌面 900px+ 使用 `--page-bg` 灰底 + 1320px `border-x` 主面板；IDE dock/状态栏与主面板同宽居中。
- 手册页隐藏 IDE 状态栏；未连接时隐藏顶栏堆/CPU/信号破折号。
- 统一卡片圆角为 `--radius`（9px），移除卡片投影与装饰渐变；手册长文段落使用 Source Serif 4（中文回退 PingFang/Noto Sans）。
- 操作演示板改为石墨/金色调，LED 光晕改为金色；平台区压缩为紧凑条，章节列表加分组标题与一行说明。

### 短屏与状态页

- 首访且视口高度 <820px 时默认收起底部面板；短屏 `--page-heading-h` 压缩到 88px，监控网格高度按顶栏/页头/dock/状态栏扣除，不再被底部面板遮挡。
- 刷写页把回滚确认与“下载并准备固件”移到升级说明之前，`#flash-activate` 仍保留在说明之后。
- 设备状态页删除重复“切换主题”，未连接时隐藏指标条与释放按钮，空图表显示“连接后显示内存 / CPU / 信号趋势”。

### 对比度、性能与发布

- 亮色 `--faint` `#666a72`、`--accent` `#7a5400`、`--amber` `#a8550a`；暗色 `--faint` `#8a8680`；关键提示改用 `--muted`。
- MyWhoosh 标识由 3506×1470 / 151 KB 压到 240×100 / 18 KB；`phone-portal-source.js` 改为首次打开手机演示时加载（离线手册仍内联）。
- 补 meta description / OG / Twitter / canonical、`<noscript>`、桌面 skip link；品牌改为 `.brand-name`，各工具页标题升级为唯一 h1；粗指针设备状态栏/按钮提升到 44px。
- 部署工作流不再复制 `device-status-mobile.html` 内部评审原型。

## 验证

- `npm run browser --prefix tests/web-flash`：完整 20 个浏览器入口全部 PASS（含 320–1600px、亮暗主题、七路由布局、操作演示、手机演示、设备状态、桥接与审计）。
- `npm test --prefix tests/web-flash`：96 项 Node 测试全部 PASS，遥测专项 PASS。
- `python3 tests/check_ble_monitor.py`：PASS；`python3 tests/test_prepare_web_flash_site.py`：17 项 OK；`python3 scripts/tools/sync_user_docs.py --check`：离线手册一致。
- `python3 scripts/tools/badcase_gate.py`：PASS 0 错误；`python3 scripts/tools/check_markdown_links.py`：102 份文档 0 错误；`python3 scripts/tools/quality_gate.py --level docs --no-build`：80 PASS / 2 WARN / 0 FAIL。
- 专项复核：连接门 12 次 Tab 全部留在门内；手册页连接成功后进入手册并启动导览，深链 `#/monitor` 返回实时监控；设备比对 primary 随采集步骤从第三方→开发板→分析切换；1366×768 首次访问默认收起底部面板且监控主区不被遮挡；`pointer: coarse` 下状态栏与主要按钮为 44px；320–1600px 全路由无横向溢出，每页仅 1 个可见 h1。
- 首屏资源：本地实测资源请求 24 项 / 289 KB（未压缩），`phone-portal-source.js` 不再首屏加载，MyWhoosh 标识 151 KB → 17.6 KB。
- 真机蓝牙、串口刷写与手机真机分享未执行；本轮只改网页与部署工作流，不改变固件、BLE、NVS 与配网门户。
