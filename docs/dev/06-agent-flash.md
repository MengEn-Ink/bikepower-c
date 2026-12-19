# Agent 刷写 Skill（esptool 优先）

日期：2026-12-18（同日更新：提示词改为只指向 Skill，刷写细节交给自动脚本）

范围：`.trae/skills/bikepower-flash/`、`tools/web/agent-prompt.js`、Pages 站点生成器与相关回归；不修改固件、BLE、NVS、配网门户和版本号。

## 背景

用户要求删除移动端文案生成模块，并把刷写入口收回到最简单的“复制提示词”模式。随后明确：esptool 优先，用户只需要插上板子并进入 BOOT 下载模式，其余流程由 Skill 文档与脚本自动完成；页面提示词只告诉 Agent 使用对应 Skill。

## 实现

### Skill 与自动脚本

- [`.trae/skills/bikepower-flash/SKILL.md`](../../.trae/skills/bikepower-flash/SKILL.md)：完整操作步骤、esptool 优先流程、BOOT/RST 用户操作、异常处理表、退出码、浏览器兜底与完成报告要求。
- [`.trae/skills/bikepower-flash/scripts/flash.py`](../../.trae/skills/bikepower-flash/scripts/flash.py)：单文件 Python 脚本，只依赖标准库与 esptool（含 pyserial），负责：
  1. 读取 `firmware/releases.json`（缺失回退 `firmware/latest.json`），默认最新版 + `generic-c3`；历史版本回滚必须带 `--confirm-rollback`。
  2. 下载 merged bin 并校验大小与 SHA256；不一致立即停止，绝不写入。
  3. 枚举串口：过滤蓝牙/虚拟串口，优先 Espressif / CP210x / CH34x / FTDI 等 USB 串口；macOS 优先 `/dev/cu.*` 并去掉重复的 `/dev/tty.*`。
  4. 逐口探测：每个波特率先 `--before no_reset`（已进入下载模式）再 `default_reset`（自动复位进下载模式），波特率 460800 → 115200；只接受 `ESP32-C3`，探测用 `--after no_reset` 留在 bootloader。
  5. 写入：`--chip esp32c3 --before <成功模式> --after no_reset write_flash --flash_mode dio --flash_freq 80m --flash_size 4MB 0x0 <bin>`。
  6. 回读：`verify_flash` 同样 `0x0`，成功后 `--after hard_reset` 复位；校验失败不自动重写。
  7. 写入失败最多重新握手并以 115200 从 `0x0` 全量重试一次；仍失败返回 `WRITE_FAILED`。
  8. 退出码：`10` esptool 缺失、`11` 无串口、`12` 非 ESP32-C3、`13` 串口占用、`14` 握手失败、`20` 选择无效、`21` 回滚未确认、`22` 下载失败、`23` 完整性失败、`30` 写入失败、`31` 校验失败、`130` 中断；`--json` 时 stdout 只输出一个 JSON 对象，进度日志走 stderr。

### 页面提示词

- `tools/web/agent-prompt.js` 只生成一句：`请使用 bikepower-flash 技能刷写 BikePower C 固件。技能文档：<公开 SKILL.md 地址>`；仅在非最新版本或非通用板型时追加 `（版本 vX，板型 Y）`。提示词不再包含固件 URL、SHA256、esptool 命令或页面 `#/flash` 地址。
- 桌面刷写页与移动首页各保留一个“复制刷写提示词”按钮；按钮文案点明用途，说明文案统一引导粘贴到 WorkBuddy、Trae、Codex 系列等 Agent，按 `bikepower-flash` 技能自动完成串口扫描、校验与刷写。
- 离线手机手册由 `scripts/tools/sync_user_docs.py` 注入同一 `agent-prompt.js`，`file://` 下使用公开 Pages 地址。

### 站点发布

- `scripts/tools/prepare_web_flash_site.py` 的 `initialize_site()` 新增 `copy_flash_skill()`：把 `.trae/skills/bikepower-flash/` 原样复制到站点 `skills/bikepower-flash/`（忽略 `__pycache__` / `*.pyc`），缺失时阻断站点生成。
- 发布后公开地址：`/skills/bikepower-flash/SKILL.md`、`/skills/bikepower-flash/scripts/flash.py`；本地预览服务复用 `initialize_site()`，与 Pages 保持一致。

## 验证

- `python3 tests/test_bikepower_flash_skill.py`：22 项离线回归，覆盖自动选口、多串口、握手模式回退、460800→115200 降速、串口占用/无串口/错芯片、SHA256 失败阻断、写入失败重试一次、校验失败不重写、回滚确认、本地固件、`--dry-run`、`--list-ports` 与 `--json` 输出。
- `node tests/test_agent_prompt_browser.cjs`：桌面与移动端按钮文案为“复制刷写提示词”，复制内容只包含 Skill 名称与公开文档 URL，非默认版本/板型追加提示；不再包含 esptool、SHA256、0x0、固件地址或 `#/flash`。
- `python3 tests/test_prepare_web_flash_site.py`：站点生成包含 `skills/bikepower-flash/SKILL.md` 与 `scripts/flash.py`，缺失 Skill 时失败。
- `python3 tests/check_ble_monitor.py`：静态门禁覆盖 Skill 文档、脚本与站点打包。
- 其他门禁：`python3 -m py_compile .trae/skills/bikepower-flash/scripts/flash.py`、`python3 scripts/tools/sync_user_docs.py --check`、`python3 scripts/tools/badcase_gate.py`、`npm test --prefix tests/web-flash`、`npm run browser --prefix tests/web-flash`。

## 边界

- 真实开发板刷写与真实 Agent 调用仍需在目标机器验收；离线测试使用 esptool 替身，不访问真实串口。
- esptool 需要本机 Python 环境；没有 esptool 时 Skill 指示运行 `python3 -m pip install --user esptool`。
- 全量 merged bin 从 `0x0` 写入会覆盖 NVS（配置与蓝牙绑定）；回滚与配置保留风险在 Skill 和用户手册中明确。
- 浏览器刷写页仅作为 esptool 不可用、没有本地 Python 或用户明确选择时的兜底。
