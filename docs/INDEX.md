# BikePower C 文档索引

源码是实现依据；[PROGRESS](../PROGRESS.md) 记录当前进度与待验收项，[技术参考](dev/01-technical-reference.md) 说明当前行为，[规则](../.trae/rules/general-rules.md) 定义约束。

## 用户入口

| 文档 | 用途 |
|---|---|
| [项目首页](../README.md) | 能力、版本边界、使用与开发入口 |
| [快速上手](user/01-quickstart.md) | 首次烧录、连接与恢复 |
| [用户手册](user/02-user-manual.md) | 按钮、配网、模拟、真实来源与跑步 |
| [硬件指南](user/03-hardware.md) | 双板接线、检测与供电 |
| [手机离线手册](user/pages-mobile-guide.html) | 从 Pages 手机手册生成的离线阅读版 |
| [在线工具台](https://mengen-ink.github.io/bikepower-c/) | 正式固件刷写、BLE 工具与手机手册 |

## 开发文档

| 文档 | 用途 |
|---|---|
| [技术参考](dev/01-technical-reference.md) | 运行时、协议、配置和门户行为（当前实现权威规格） |
| [固件安全](dev/02-firmware-security.md) | 编译加固及硬件安全方案 |
| [Badcase 门禁](dev/73-badcase-gates.md) | 已发生事故固化的自动检查（BC-01..04）与提交流程纪律 |
| [Pages 视频演示与网页端复核](dev/75-pages-video-demo-and-audit.md) | 首页视频、移动端演示与网页端复核 |
| [Agent 刷写 Skill](dev/76-agent-flash.md) | 页面复制刷写提示词与 bikepower-flash 技能 |
| [手机配网页异常诊断](dev/77-mobile-portal-diagnosis.md) | 旧浏览器兼容缺陷复现、内嵌页面校验与未确认根因的现场边界 |
| [性能与边界复核](dev/78-performance-boundaries.md) | 通常负载与容量边界实测、协议与里程修复、架构保留项及未验清单 |
| [桥接兼容性诊断](dev/79-bridge-compatibility-diagnosis.md) | 扫描/测试失败复现、分阶段优化与真实功率计验收矩阵 |

## 配图

配图唯一来源为 `images/`：[引脚](images/hardware-pinout.svg)、[架构](images/architecture.svg)、[按钮状态](images/button-led-state.svg)、[主循环](images/main-loop-flow.svg)、[WiFi 共存](images/rf-wifi-flow.svg) 与[真实串口选择截图](images/web-flash-serial-port.jpg)。

[AGENTS](../AGENTS.md) · [更新日志](../CHANGELOG.md) · [项目规则](../.trae/rules/general-rules.md) · [编码风格](../.trae/rules/coding-style.md) · [硬件约束](../.trae/rules/hardware-constraints.md) · [RF 共存](../.trae/rules/wifi-ble-mutex.md)
