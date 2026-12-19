# BikePower C 文档索引

源码是实现依据；[PROGRESS](../PROGRESS.md) 记录当前进度与待验收项，[技术参考](dev/01-technical-reference.md) 说明当前行为，[规则](../.trae/rules/general-rules.md) 定义约束。

文档按主题连续编号。`docs/dev/03-generated-project-facts.md` 与 `docs/user/04-mobile-guide.html` 是生成物，分别由 `doc_facts.py --write` 和 `sync_user_docs.py` 更新。

## 用户入口

| 编号 | 文档 | 用途 |
|---|---|---|
| — | [项目首页](../README.md) | 能力、版本边界、使用与开发入口 |
| 01 | [快速上手](user/01-quickstart.md) | 首次烧录、连接与恢复 |
| 02 | [用户手册](user/02-user-manual.md) | 按钮、配网、模拟、真实来源与跑步 |
| 03 | [硬件指南](user/03-hardware.md) | 双板接线、检测与供电 |
| 04 | [手机离线手册](user/04-mobile-guide.html) | 从 Pages 手机手册生成的离线阅读版 |
| — | [在线工具台](https://mengen-ink.github.io/bikepower-c/) | 正式固件刷写、BLE 工具与手机手册 |

## 开发文档

| 编号 | 文档 | 用途 |
|---|---|---|
| 01 | [技术参考](dev/01-technical-reference.md) | 运行时、协议、配置和门户行为（当前实现权威规格） |
| 02 | [固件安全](dev/02-firmware-security.md) | 编译加固、Flash 加密与 Secure Boot 方案 |
| 03 | [源码事实摘要](dev/03-generated-project-facts.md) | 自动生成的版本、schema、路由与生产模块清单 |
| 04 | [Badcase 门禁](dev/04-badcase-gates.md) | 已发生事故固化的自动检查（BC-01..04）与提交流程纪律 |
| 05 | [Pages 视频演示与网页端复核](dev/05-pages-video-demo-and-audit.md) | 首页视频、移动端演示、主题与网页端复核 |
| 06 | [Agent 刷写 Skill](dev/06-agent-flash.md) | 页面复制刷写提示词与 bikepower-flash 技能 |
| 07 | [手机配网页异常诊断](dev/07-mobile-portal-diagnosis.md) | 旧浏览器兼容缺陷复现、内嵌页面校验与现场边界；[测试证据](dev/07-mobile-portal-diagnosis.json) |
| 08 | [性能与边界复核](dev/08-performance-boundaries.md) | 通常负载与容量边界实测、协议与里程修复、未验清单 |
| 09 | [桥接兼容性诊断](dev/09-bridge-compatibility-diagnosis.md) | 扫描/测试失败复现、分阶段优化与真实功率计验收矩阵 |

## 配图

| 配图 | 用途 |
|---|---|
| [软件架构](images/architecture.svg) | 应用层、纯 C 领域层与 ESP-IDF 平台层的边界 |
| [主循环数据流](images/main-loop-flow.svg) | 50 ms 主任务与 1000 ms BLE 通知的双节拍 |
| [按钮与 LED 状态](images/button-led-state.svg) | 短按、长按、确认窗口与配网状态机 |
| [硬件引脚对照](images/hardware-pinout.svg) | 通用 ESP32-C3 与 M5Stamp C3 的按钮、LED 和检测脚 |
| [WiFi / BLE 共存](images/rf-wifi-flow.svg) | `radio_ctrl` 入口、BLE 在线与 300 秒退出链路 |
| [README 亮色横幅](images/readme-banner-light.svg) · [暗色横幅](images/readme-banner-dark.svg) | GitHub README 双主题封面 |
| [合宙 ESP32-C3 官方参考](images/luatos-core-esp32c3-official-reference.png) | 板卡外观与接口参考，不替代原厂资料 |
| [网页端选择串口](images/web-flash-serial-port.jpg) | Chrome / Edge 刷写时的真实串口选择界面 |

[AGENTS](../AGENTS.md) · [更新日志](../CHANGELOG.md) · [项目规则](../.trae/rules/general-rules.md) · [编码风格](../.trae/rules/coding-style.md) · [硬件约束](../.trae/rules/hardware-constraints.md) · [RF 共存](../.trae/rules/wifi-ble-mutex.md)
