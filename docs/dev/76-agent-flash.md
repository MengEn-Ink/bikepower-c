# Agent 刷写提示词

日期：2026-12-18

范围：`tools/web/` Pages 静态站、离线手机手册与浏览器回归；不修改固件、BLE、NVS、配网门户和版本号。

## 背景

用户要求删除移动端文案生成模块，并把刷写入口收回到最简单的“复制提示词”模式：页面只提供一个复制按钮，用户把提示词粘贴到 Codex、Claude Code 等 Agent 中，由 Agent 打开刷写页或调用本机 `esptool` 完成刷写。

## 实现

- 删除移动端文案生成模块：移除 `listing-share.js`、`listing-share.css`、页头入口、弹窗、离线手册注入与专项测试。
- 新增 `tools/web/agent-prompt.js`：生成一条包含刷写页地址、当前固件版本、板型、同源固件地址、SHA256 和 `esptool` 备用路径的提示词，并负责剪贴板复制与状态反馈。
- 桌面刷写页保留原有手动刷写流程，在页头增加一个紧凑的“复制 Agent 提示词”按钮；移动首页在首屏增加同一个复制按钮，不展示额外面板、诊断状态机或 WebUSB 工作区。
- 提示词内容：优先打开 `#/flash` 自动完成串口选择、下载校验和 `0x0` 全量刷写；浏览器无法操作串口窗口时，下载同源固件、核对 SHA256 并用本机 `esptool` 写入 `0x0`；遇到串口占用、驱动、BOOT/RST 或校验失败时自动排查并报告结果。
- 离线手机手册同步保留复制按钮与通用提示词；`sync_user_docs.py` 把 `agent-prompt.js` 注入离线手册，不依赖网络。

## 验证

- `node tests/test_agent_prompt_browser.cjs`：桌面与移动端只出现一个复制按钮，复制内容包含版本、板型、页面地址、`esptool`、SHA256 与 `0x0`；不出现旧 Agent 面板或文案弹窗。
- `python3 tests/check_ble_monitor.py`：静态门禁通过，确认复杂 Agent 工作流已移除。
- `python3 tests/test_prepare_web_flash_site.py`：站点打包包含 `agent-prompt.js`，不包含已删除模块。
- `python3 scripts/tools/sync_user_docs.py --check`：离线手机手册与 Pages 来源一致。
- 既有刷写、移动首页、离线手册与 21 个浏览器入口回归通过。

## 边界

- 页面不接入远程大模型，不上传设备信息或固件；复制行为完全在本地完成。
- 是否能够自动点击浏览器串口窗口取决于用户粘贴到的 Agent 是否具备浏览器控制能力；提示词同时提供本机 `esptool` 备用路径。
- 实体开发板刷写与真实 Agent 自动化需在目标环境验收；当前测试使用浏览器替身，不访问硬件。
