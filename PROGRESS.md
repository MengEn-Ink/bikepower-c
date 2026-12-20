# BikePower C — 项目进度

> 当前行为：[技术参考](docs/dev/01-technical-reference.md)
> 当前固件版本：v4.5.3（候选，2026-12-13，编译通过待发布）；上一正式版 `v4.5.2`（tag `v4.5.2`，2026-12-08）；C + ESP-IDF v5.5.7 + NimBLE，ESP32-C3
> 主仓库：[github.com/MengEn-Ink/bikepower-c](https://github.com/MengEn-Ink/bikepower-c)
> 发布与部署：GitHub Release + GitHub Actions + GitHub Pages（唯一链路）
> 完整历史版本记录、实板证据与失败项见 [CHANGELOG](CHANGELOG.md)。

## 当前状态（2026-12-20）

- 固件：v4.5.3 候选已编译通过；C + ESP-IDF v5.5.7 + NimBLE，ESP32-C3；真实桥接、模拟骑行/跑步、WiFi 配网门户、BLE 配置与遥测均已实现。
- 最新修复：配置空白重复扫描、跑步里程逐拍截断、功率/踏频极值及设备分析解码不一致；Pages 长曲线光标改为有界查询。领域 6273/0，控制 mailbox、Badcase、页面审计/门户输入/恢复浏览器回归与 ESP-IDF 构建通过（应用 1,206,224 字节）；测试口径与待验项见[性能与边界复核](docs/dev/08-performance-boundaries.md)。
- ESP-IDF 升级（2026-12-20）：框架由 v5.5.4 同线升至 v5.5.7。干净默认配置的通用板与 M5Stamp 变体均编译通过（应用 1,273,392 字节；5.5.4 干净通用板对照 1,206,368 字节）；host 6273/0、docs 门禁 53 PASS/2 WARN/0 FAIL、Badcase 0、配置一致性 276/0、GitHub 契约通过；`test_ble_standard_contract.py` 与 `test_control_delivery.py` 用 zig cc（ASan/UBSan）在本机 Windows 复跑通过，并已接入 CI `quick-harness` 在 ubuntu 自动运行；全量门禁 60 PASS/2 WARN/0 FAIL，推送后 GitHub Actions CI 结论 success。新增的 NimBLE 绑定/安全默认与收紧后的 GATT 缓存上限已记录到 CHANGELOG；真机复验（2026-12-21 00:00–00:13，COM205 通用板，刷 5.5.7 前已全量备份 5.5.4 固件至 `build/device-audit/flash-before-idf557.bin`）通过：串口启动无 panic，复位至 BLE 广播中位约 1.17s，`ble_selftest.py`（绑定/五服务/DIS/FTMS/ERG 200W 收敛 199W/Stop）与 `ble_config_e2e.py`（八组配置事务/重启 NVS/GATT 重建/恢复）以及 `device_soak_5min.py`（120s、4 轮、0 失败、60 条 CPS 通知）全部通过，随后 10 分钟长时耐久（600s、20 轮、0 失败、305 条 CPS 通知）通过；未覆盖项：绑定满 4 后轮换替换、SoftAP 物理长按配网与共存、M5Stamp 实物板。
- 刷写流程（2026-12-20）：网页刷写收敛为一键操作——进入刷写页自动预下载校验，主按钮“一键刷写 vX.Y.Z”（默认整片清除配置与绑定），ESP Web Tools 弹窗跳过列表/擦除/确认页并隐藏串口日志，仅显示阶段进度；成功合并为页内单张卡片，失败保留弹窗排障说明。相关文档与测试已同步。
- 门户与 Pages：设备门户为前端三件套 `main/web/`（`scripts/inline_static.py` 编译时内联）；Pages 以 `tools/web/` 为唯一站点来源，`docs/user/04-mobile-guide.html` 由 `python3 scripts/tools/sync_user_docs.py` 生成；视频演示、固件刷写、BLE 工具与手机手册已上线。2026-12-20 完成 AI Hero 主题深化：新增 `--band` / `--accent-panel` / `--accent-line` / `--ring` 令牌与主题焦点环、首页五入口任务导航、整幅分段带、平面卡片、四栏站点地图页脚；门户中性表面与品牌色对齐 Pages 暖纸 / 暖黑。
- 升级方式：当前固件升级走电脑端网页烧录，手机端不支持烧录。
- 刷写：网页端 Web Serial 刷写 + `.trae/skills/bikepower-flash`（esptool 自动刷写技能，站点发布到 `/skills/bikepower-flash/`）。
- 门禁：`python3 scripts/tools/quality_gate.py --level docs`（文档与常量门禁）、`npm test --prefix tests/web-flash`、`npm run browser --prefix tests/web-flash`。
- 已知限制：物理按钮/LED 灯效、真实功率计物理断电恢复等仍需真机人工确认；完整历史待办见 CHANGELOG 与相关提交说明。
