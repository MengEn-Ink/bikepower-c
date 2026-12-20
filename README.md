<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme-banner-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/readme-banner-light.svg">
    <img src="docs/images/readme-banner-light.svg" alt="BikePower C，把骑行数据变成可控的信号" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/MengEn-Ink/bikepower-c/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/MengEn-Ink/bikepower-c/ci.yml?branch=main&amp;style=flat-square&amp;labelColor=171512&amp;color=f5c451"></a>
  <img alt="ESP32-C3" src="https://img.shields.io/badge/ESP32--C3-BLE%205.0-f5c451?style=flat-square&amp;labelColor=171512">
  <img alt="C11" src="https://img.shields.io/badge/C11-ESP--IDF%205.5.4-f5c451?style=flat-square&amp;labelColor=171512">
  <img alt="Source" src="https://img.shields.io/badge/source-v4.5.3-f5c451?style=flat-square&amp;labelColor=171512">
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-f5c451?style=flat-square&amp;labelColor=171512"></a>
</p>

<p align="center">
  <a href="https://mengen-ink.github.io/bikepower-c/"><b>打开在线工具台</b></a>
  &nbsp;·&nbsp;
  <a href="docs/user/01-quickstart.md">快速上手</a>
  &nbsp;·&nbsp;
  <a href="docs/user/02-user-manual.md">用户手册</a>
  &nbsp;·&nbsp;
  <a href="docs/INDEX.md">文档索引</a>
</p>

> **一瓦一踏，皆有回声。**
>
> BikePower C 是一块把骑行数据变成可验证信号的 ESP32-C3 开发板。它在 BLE 侧模拟骑行与跑步设备，在真实功率计侧接收并校正 CPS 数据，再用一套手机和电脑都能读懂的界面，把配置、刷写与适配排查收进同一块屏幕。

## 01 · 信号

BikePower C 面向的从来不只是“能连上”。它更关心三件事：数据是否真实、状态是否可读、异常之后能否自己回来。

| 维度 | BikePower C |
|---|---|
| 形态 | ESP32-C3 单板，C11 + ESP-IDF v5.5.4 + NimBLE |
| 协议 | BLE 5.0 · CPS · HRS · CSC · FTMS · DIS |
| 链路 | 2 个下游客户端 + 1 个上游 CPS 功率计 |
| 骑行 | 固定功率、配速机器人、FTMS ERG、真实功率计桥接 |
| 跑步 | 速度、步频、心率、累计距离；FTMS Start / Stop / Reset |
| 配网 | BLE 共存 SoftAP，300 秒会话，参数写入 NVS |
| 工具 | 网页刷写、实时监控、设备比对、健康检查、设备状态 |

## 02 · 能力

| 能力 | 你会得到什么 |
|---|---|
| **模拟骑行 / 跑步** | 可配置功率、踏频、心率、配速与距离；骑行和跑步使用互斥的 GATT 服务表，避免客户端读到矛盾的设备身份。 |
| **真实功率计桥接** | 最多保存 3 台 CPS 功率计，共享固定偏移或整数百分比校正。真实 0 W 保持 0 W；掉线、复位或停脚后持续搜索，恢复两份合法样本才重新输出。 |
| **双下游 + 单上游** | 最多两个下游客户端同时接收同一份运动快照；一个真实 CPS 上游连接保留给功率计。模拟 FTMS 只有一个控制者，真实桥接不提供 FTMS 或上游阻力控制。 |
| **设备配网** | 长按 BOOT 并二次确认后才开启临时热点。手机连接 `BPW_XXXX` 后配置页自动弹出；保存、续期和关闭都走带 revision 的事务，失败保留草稿。 |
| **Pages 工具台** | 电脑端完成网页刷写、实时曲线、GATT 比对、配置读写、健康检查与设备状态；手机端打开同一套配置页和离线使用手册。 |

> 在线入口：**[mengen-ink.github.io/bikepower-c](https://mengen-ink.github.io/bikepower-c/)**。网页刷写只提供正式 GitHub Release；当前源码版本为 `v4.5.3` 候选，正式状态以 [PROGRESS](PROGRESS.md) 和 [Releases](https://github.com/MengEn-Ink/bikepower-c/releases) 为准。

## 03 · 一眼看懂

```text
真实功率计 ──CPS──┐
                  ├── 校正 / 失效保护 ── 同一快照 ──┬── 下游客户端 A
模拟引擎 ──功率/踏频/心率/配速──┘                  └── 下游客户端 B

BOOT 按钮 ──长按确认── SoftAP ── 手机配置页 ── NVS
电脑 Chrome / Edge ── Web Serial ── 正式 Release 固件
```

应用层在 `main/`，纯 C 领域算法在 `components/bikepower_domain/`。BLE 配置、上游桥接、射频生命周期和网页门户各自有明确边界，状态变化尽量收敛成可测试的领域结果。

## 04 · 硬件

| 板型 | BOOT 按钮 | 状态 LED | 识别方式 |
|---|---|---|---|
| 通用 ESP32-C3 | GPIO9，按下为低电平 | GPIO12，低电平点亮 | 启动时检测外部上拉 |
| M5Stamp C3 | GPIO3，外部上拉 | GPIO2，SK6812 RGB | GPIO3 输入下拉读高 |

启动时先用 GPIO3 输入下拉检测外部上拉，识别板型后恢复引脚。接线、供电和检测限制见 [硬件指南](docs/user/03-hardware.md)。

<p align="center">
  <img src="docs/images/hardware-pinout.svg" alt="BikePower C 双板型引脚图" width="92%">
</p>

### 按钮与配网

| 操作 | 行为 |
|---|---|
| 短按 BOOT 按钮 | 功率减小一档，默认 20W |
| 按住超过 0.5s | 每 200ms 增加一档 |
| 按住满 2s 后松开 | 临时调整恢复原值，进入开启热点确认窗口 |
| 3s 确认窗口内再按一次 | 开启 WiFi 热点 |
| 确认窗口内不操作 | 自动取消，保持 BLE 工作 |

手机连接 `BPW_XXXX`，密码 `12345678`。配置页会自动弹出，只有没有弹出时才需要手动打开 `http://192.168.4.1`。点击“保存并应用”并等待成功回显，再点击“关闭 WiFi”并确认，或等待倒计时结束。关闭热点不提交未保存草稿。

默认 LED：慢闪表示广播，常亮表示已连接，快闪表示确认窗口，配网时慢闪。M5Stamp C3 对应蓝 / 绿 / 黄 / 青色；自定义和静默配置以设备实际设置为准。详见 [用户手册](docs/user/02-user-manual.md)。

## 05 · 开始使用

1. 电脑 Chrome / Edge 打开[在线工具台](https://mengen-ink.github.io/bikepower-c/)，用能传数据的 USB 线连接开发板。
2. 选择板型，核对正式版本与 SHA256；页面会自动下载并校验固件。点击“一键刷写”，在浏览器弹窗里主动选择串口，随后自动清除配置、写入并校验。
3. 完成后释放串口并重启设备，点击“连接蓝牙设备”，在运动 App 中搜索 `BikePower`。

完整刷写流程、失败恢复和离线手册见 [快速上手](docs/user/01-quickstart.md) 与 [手机离线手册](docs/user/04-mobile-guide.html)。设备内 OTA 已移除，升级统一走电脑网页刷写。

## 06 · 开发与验证

准备 ESP-IDF v5.5.4 后：

```bash
idf.py build
make -C test run
python3 scripts/tools/quality_gate.py --no-build
```

CI 在 Ubuntu 与 macOS 上构建实际 ESP32-C3 固件，同时运行文档门禁、Node 测试和 Playwright 浏览器回归。日常增量构建可以用：

```bash
python3 scripts/tools/dev_workflow.py build --mode production --board generic
```

需要烧录时使用 `./scripts/flash_latest.sh`，双板构建使用 `./scripts/build_all.sh`。构建缓存会记录源码、配置、Git 身份与三个镜像的哈希；候选打包仍需校验这些身份，正式发行额外要求当前版本的真机证据。

本地预览 Pages 与设备门户：

```bash
python3 tests/mock_server.py --bind 127.0.0.1 --port 8080
python3 scripts/tools/serve_ble_monitor.py
```

分别访问 `http://127.0.0.1:8080/` 和 `http://127.0.0.1:8766/`。Pages 预览不拉取发行固件，刷写入口显示不可用。

### 目录

| 目录 | 用途 |
|---|---|
| `main/` | 应用入口、状态机、BLE 服务、配网门户与射频控制 |
| `components/bikepower_domain/` | 纯 C 领域算法，可 host 单测 |
| `main/web/` | 设备门户前端三件套，编译时内联 |
| `tools/web/` | Pages 电脑工具台与手机离线手册 |
| `test/`、`tests/` | C host 单测、协议基准、静态门禁与网页回归 |
| `scripts/` | 构建、烧录、发布与维护工具 |
| `docs/` | 使用说明、技术参考、诊断记录与配图 |

## 07 · 文档地图

| 想了解 | 从这里开始 |
|---|---|
| 第一次刷写与连接 | [快速上手](docs/user/01-quickstart.md) |
| 按钮、配网、模拟与桥接 | [用户手册](docs/user/02-user-manual.md) |
| 接线、供电与双板差异 | [硬件指南](docs/user/03-hardware.md) |
| 当前实现与协议边界 | [技术参考](docs/dev/01-technical-reference.md) |
| 固件安全与发布门禁 | [固件安全](docs/dev/02-firmware-security.md) · [Badcase 门禁](docs/dev/04-badcase-gates.md) |
| Pages 页面与演示视频 | [视频演示与网页端复核](docs/dev/05-pages-video-demo-and-audit.md) |
| Agent 自动刷写 | [Agent 刷写 Skill](docs/dev/06-agent-flash.md) |
| 当前进度与已知限制 | [PROGRESS](PROGRESS.md) · [CHANGELOG](CHANGELOG.md) |
| 全部文档与配图 | [文档索引](docs/INDEX.md) |

## 08 · 运行边界

**网页刷写只提供正式 GitHub Release。** 当前固件 `v4.5.3` 为通用 ESP32-C3 候选版，M5Stamp C3 保留历史版本。完整设备矩阵、三链路 / WiFi 峰值、SC 直接指示与其他系统兼容性尚未取得全部实板证据，不宣称 Bluetooth 完整认证。

物理按钮、LED 灯效、真实功率计物理断电恢复和第三方 App 兼容性仍需按设备实际验证；自动化通过不等于全部硬件验收通过。精确构建、验收和发行状态以 [PROGRESS](PROGRESS.md) 与对应镜像证据为准。

<p align="center">
  <sub>BikePower C · C11 / ESP-IDF v5.5.4 / NimBLE · 为每一次踩踏，留下一条可验证的信号。</sub>
</p>
