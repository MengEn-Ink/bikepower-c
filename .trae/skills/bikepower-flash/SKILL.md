---
name: "bikepower-flash"
description: "BikePower C（ESP32-C3）固件自动刷写：优先用 esptool，自动扫描串口、下载并校验 SHA256、从 0x0 全量写入并 verify_flash 回读校验。Invoke when 用户要刷写/升级/回滚/恢复 BikePower C 固件，或说用 Agent 刷写固件。"
---

# BikePower C 固件刷写 Skill（esptool 优先）

## 目标与用户操作

用户只需要做两件事：

1. 用能传数据的 USB 线把 BikePower C 开发板插到电脑。
2. 如果开发板没有自动进入下载模式：按住 BOOT 按钮不放 → 短按一下 RST → 松开 RST → 再松开 BOOT。

其余步骤（读取固件索引、下载、SHA256 校验、扫描串口、识别 ESP32-C3、写入、回读校验、复位）全部由本 Skill 的脚本自动完成。不要要求用户手动选串口、手动敲 esptool 命令或手动核对哈希。

## 适用边界

- 目标芯片固定 ESP32-C3；板型默认 `generic-c3`（通用 ESP32-C3）；版本默认最新正式版。
- 固件是 merged bin，固定从 `0x0` 全量写入，会覆盖 NVS（配置与蓝牙绑定）。需要保留配置时先提醒用户导出配置。
- 用户明确要求回滚到历史版本时，必须先向用户确认；确认后加 `--confirm-rollback`。
- 只刷写 BikePower C 固件；不要改写入偏移、不要换芯片参数、不要跳过 SHA256 或回读校验。

## 文件与地址

- 仓库内脚本：`.trae/skills/bikepower-flash/scripts/flash.py`
- 在线技能文档：`https://mengen-ink.github.io/bikepower-c/skills/bikepower-flash/SKILL.md`
- 在线脚本：`https://mengen-ink.github.io/bikepower-c/skills/bikepower-flash/scripts/flash.py`
- 固件索引：`https://mengen-ink.github.io/bikepower-c/firmware/releases.json`

仓库里已有脚本就直接用；没有就下载到临时目录（脚本是单文件，只依赖 Python 标准库 + esptool）：

```bash
curl -fsSL https://mengen-ink.github.io/bikepower-c/skills/bikepower-flash/scripts/flash.py -o /tmp/bikepower-flash.py
```

## 操作步骤

1. 检查 Python 与 esptool：

   ```bash
   python3 --version
   python3 -m esptool version
   ```

   没有 esptool 时先安装：

   ```bash
   python3 -m pip install --user esptool
   ```

2. 先做只读预检（只下载校验固件、列串口、打印计划，不打开串口也不写设备）：

   ```bash
   python3 .trae/skills/bikepower-flash/scripts/flash.py --dry-run
   ```

   核对输出的版本、板型、固件大小、SHA256、串口候选与计划命令。

3. 让用户插上开发板并进入 BOOT 下载模式（BOOT + RST，见上）。

4. 执行刷写（自动扫描串口、探测 ESP32-C3、460800 失败自动降 115200、写入后 `verify_flash`）：

   ```bash
   python3 .trae/skills/bikepower-flash/scripts/flash.py
   ```

   常用参数：

   ```bash
   python3 .../flash.py --port /dev/cu.usbmodem1101        # 指定串口
   python3 .../flash.py --version v4.5.2 --confirm-rollback  # 回滚（先征得用户确认）
   python3 .../flash.py --board m5stamp-c3                 # 指定板型
   python3 .../flash.py --json                             # stdout 只输出一个 JSON 对象
   ```

5. 脚本成功后确认设备已硬复位：LED 慢闪，蓝牙广播 `BP_xxxx`。按“完成报告”向用户汇报。

## 脚本实际行为（排障依据）

- 读取 `firmware/releases.json`（缺失时回退 `firmware/latest.json`），按 `--version` / `--board` 选择固件。
- 下载 merged bin 到临时目录，校验字节数与 SHA256；不一致立即停止，绝不写入。
- 枚举串口：过滤蓝牙等虚拟串口，优先 Espressif / CP210x / CH34x / FTDI 等 USB 串口，macOS 优先 `/dev/cu.*`。
- 逐个串口探测：每个波特率先 `--before no_reset`（已进入下载模式）再 `default_reset`（自动复位进下载模式），波特率 460800 → 115200；只有识别到 `ESP32-C3` 才继续。
- 写入命令（脚本内部调用，固定 `0x0`）：

  ```text
  python3 -m esptool --chip esp32c3 --port <PORT> --baud <BAUD> \
    --before <MODE> --after no_reset \
    write_flash --flash_mode dio --flash_freq 80m --flash_size 4MB 0x0 <firmware>
  ```

- 写入后执行 `verify_flash`（同样 `0x0`），成功后 `--after hard_reset` 复位。
- 写入失败会重新握手并以 115200 从 `0x0` 全量重试一次；校验失败不会自动重写，直接停止并报告。

## 异常处理

| 退出码 | 现象 | 处理 |
|---|---|---|
| 10 `ESPTOOL_MISSING` | 找不到 esptool | 运行 `python3 -m pip install --user esptool` 后重试；确认 `python3 -m esptool version` 可用。 |
| 11 `NO_PORT` | 没有发现串口 | 换能传数据的 USB 线、直插电脑 USB 口；确认驱动（CP210x / CH34x / FTDI）；macOS 看 `/dev/cu.*`，Windows 看设备管理器 COM 口。 |
| 12 `NO_ESP32C3` | 串口上的不是 ESP32-C3 | 确认连接的是 BikePower C 开发板；多个串口设备时用 `--port` 指定。 |
| 13 `PORT_BUSY` | 串口被占用 | 关闭串口助手、Arduino IDE、其他刷写工具或其他占用串口的程序后重试。 |
| 14 `HANDSHAKE_FAILED` | 无法握手 | 让用户按住 BOOT → 短按 RST → 松开 RST → 松开 BOOT，再重跑脚本；确认供电与数据线。 |
| 21 `CONFIRM_REQUIRED` | 选择了历史版本 | 这是回滚：先向用户确认，确认后加 `--confirm-rollback` 重试。 |
| 22 `DOWNLOAD_FAILED` | 固件或索引下载失败 | 检查网络或 `--base-url`；也可以 `--firmware <本地 bin> --sha256 <哈希>` 离线刷写。 |
| 23 `INTEGRITY_FAILED` | 大小或 SHA256 不一致 | 停止，不要写入；重新下载或重新获取固件。 |
| 30 `WRITE_FAILED` | 写入失败 | 重新进入下载模式后重跑脚本（从 `0x0` 全量重写）；检查数据线、供电和串口占用。 |
| 31 `VERIFY_FAILED` | 回读校验失败 | 不要忽略校验结果；重新下载并核对 SHA256 后重跑。 |
| 130 `INTERRUPTED` | 写入被中断 | 重新进入下载模式，重跑脚本全量重写。 |

补充规则：

- 写入失败最多自动重试一次；仍失败就停下来向用户说明，不要无限重试。
- 浏览器刷写只作兜底：仅当 esptool 不可用、用户没有本地 Python，或用户明确要求时，才使用 `https://mengen-ink.github.io/bikepower-c/#/flash`（需要桌面 Chrome / Edge，并手动选择系统串口）。
- 不要绕过 SHA256 校验，不要把写入地址改成 `0x0` 以外的值，不要用 `--force` 之类的危险参数。

## 完成报告

刷写成功后向用户报告：版本与板型、固件文件名与 SHA256、串口与波特率、写入地址 `0x0`、`verify_flash` 结果、设备已复位（LED 慢闪 / 广播 `BP_xxxx`）。中途如果降过速或重试过，也要说明。
