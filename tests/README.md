# tests/ 说明

本目录保留网页回归、站点生成、文档门禁与少量离线工具；设备/真机脚本与历史用例已随 2026-12-19 精简移除，历史记录见 `CHANGELOG.md`。

## 网页回归（Node / Playwright）

- `npm test --prefix tests/web-flash`：DOM / 会话 / 页面体验 / 遥测等 Node 测试（见 `tests/web-flash/package.json`）。
- `npm run browser --prefix tests/web-flash`：Playwright 浏览器回归（主题、布局、视频、刷写、门户、设备状态、审计等 21 个入口）。

## 文档与静态门禁

- `python3 scripts/tools/quality_gate.py --level docs`：必备资产、常量一致性、BLE 监控门禁、站点生成器、Skill 回归、Badcase、源码事实、Markdown 链接与离线手册同步。
- `python3 tests/check_config_consistency.py`：配置 / 文档 / 前端常量一致性（TC-3c）。
- `python3 tests/check_ble_monitor.py`：`tools/web/ble-monitor.html` 结构、内联语法与视频资源门禁（TC-3k）。
- `python3 tests/test_prepare_web_flash_site.py`：站点生成器回归（TC-WEB-FLASH）。
- `python3 tests/test_bikepower_flash_skill.py`：`bikepower-flash` Skill 自动刷写回归。
- `python3 tests/check_github_workflows.py`：GitHub Actions 与仓库治理契约。
- `python3 tests/test_ble_standard_contract.py`：FTMS、广播、多客户端与跑步通知契约回归。
- `python3 tests/test_control_delivery.py`：控制点、CCCD 与生产 mailbox 回归。
- `python3 scripts/tools/badcase_gate.py`：Badcase 约束 BC-01..04。
- `python3 scripts/tools/check_markdown_links.py`：Markdown 相对链接与锚点。
- `python3 scripts/tools/sync_user_docs.py --check`：离线手机手册来源一致性。

## 本地工具

- `python3 scripts/tools/serve_ble_monitor.py`：本地预览服务（支持 Range 分段，默认指向 `tools/web/ble-monitor.html`）。
- `python3 tests/analyze_fit_reference.py <ride.fit> --verify tests/fixtures/ride_reference_metrics.json`：FIT 骑行记录 1Hz 统计基线提取与复验。
- `tests/mock_server.py`：手机配置页离线模拟接口（供 `scripts/tools/build_phone_demo.py` 使用）。
