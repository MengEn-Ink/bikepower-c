# Pages 首页视频演示与网页端复核

日期：2026-12-18

范围：`tools/web/` Pages 静态站、离线手机手册、本地预览服务、Pages 站点构建与浏览器回归；不修改固件、BLE、NVS、配网门户和版本号。

## 背景

用户要求把 BikePower C 使用说明视频接入 Pages 首页并居中展示，同时对整个网页端重新审核、优化后发布上线。

## 本轮改动

### 首页视频演示

- 新增同源视频资源 `tools/web/usage-demo.mp4`（67.5 秒，1920×1080，30 fps，H.264 + AAC，火山引擎豆包语音 Doubao TTS 3.0 · 云舟 3.0）和 1280×720 封面 `tools/web/usage-demo-poster.jpg`。
- 桌面首页改为居中主视觉：保留唯一主操作“打开固件刷写”，增加次要入口“观看使用演示”，最新固件状态改为紧凑横条。
- 首页新增居中 16:9 视频区，使用 `preload="none"` 与本地封面，不把 5.7 MB 视频纳入首屏加载；中央播放覆盖层与原生 `controls` 并存。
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
- 视频规格：67.5 秒，1920×1080，30 fps，H.264 `yuv420p` + AAC 48 kHz 双声道；响度 -16.2 LUFS，真峰值 -1.1 dBFS；场景间底噪约 -91 dB。

## 发布

提交并推送 `main` 后，由 CI 通过触发 `Deploy BLE Monitor and Web Flasher` 工作流部署 GitHub Pages；上线后复核首页、视频 Range 响应、封面与手机端引导页。
