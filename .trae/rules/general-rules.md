# 项目概览（BikePower C）

<!-- stability: tier-2 (稳定，随项目结构变更) -->
<!-- rule-id-prefix: PR -->

## 项目信息
- **名称**：BikePower C — ESP32-C3 蓝牙功率计模拟器（C 重写版）
- **运行环境**：ESP-IDF v5.5.7 + NimBLE + FreeRTOS（非 MicroPython）
- **硬件平台**：合宙 ESP32-C3（RISC-V 单核 160MHz, 400KB SRAM, WiFi+BLE5.0）
- **当前版本**：以 `main/bikepower_config.h` 为准；发布进度及当前候选验收见 `PROGRESS.md`，不得沿用历史版本的 PASS。
- **主仓库**：git@github.com:MengEn-Ink/bikepower-c.git
- **构建/烧录**：`idf.py build` / `idf.py -p <port> flash monitor`

## 强制规则
1. **蓝牙优先**：BLE 是核心功能，配网默认保持在线；仅共存初始化失败兜底时由 `radio_ctrl` 主动停 BLE。
2. **WiFi/BLE 射频共用**：WiFi 启停必须经 `radio_ctrl`，配网走 coex 共存模式（见 wifi-ble-mutex.md）。
3. **异常恢复**：BLE 初始化失败走可控恢复（记录 + 必要时 `esp_restart()`）。
4. **分阶段验证**：每阶段编译 → 烧录 → 真机验证 → 分批提交推送，禁止只写不验证。
5. **代码改动同步文档**：改代码必须同步 PROGRESS.md / 规则 / CHANGELOG。
6. **按功能分批提交**：不相关变更不混进同一 commit。
7. **commit 后立即 push**（最高优先级）。
8. **PR 合并后自动清理分支**：按下文流程删除已合并的工作分支及关联 worktree，保持本地和远程分支整洁，清理结果必须纳入交付说明。

## 文档命名规范（强制）

`docs/` 只保留当前有效的产品与开发文档，历史变化统一记录在 `CHANGELOG.md`：

| 规则 | 说明 |
|------|------|
| 分类子目录 | `docs/user/`（产品使用）、`docs/dev/`（开发与技术）、`docs/images/`（配图） |
| 格式 `NN-名称.md` | NN 为两位数字前缀，按主题连续排列；新增取当前最大编号 +1；重排时同步全仓引用 |
| kebab-case | 名称用小写+连字符（如 `ota-user-guide`） |
| 例外：`INDEX.md` | 索引文件留在 `docs/` 根，不加编号 |
| 例外：`images/` 子目录 | 图片资源留在 `docs/images/`，不编号 |
| 生成物例外 | `docs/dev/03-generated-project-facts.md` 与 `docs/user/04-mobile-guide.html` 由脚本生成，不手工编辑 |
| 移动/重命名同步 | 必须同步更新 INDEX.md、跨文件交叉引用，以及门禁脚本（`tests/check_config_consistency.py`、`scripts/tools/quality_gate.py`）中硬编码的文档路径 |
| 禁止无编号文档 | 禁止在分类子目录放无编号的 .md |
| 禁止本机链接 | 文档链接必须使用仓库相对路径，禁止 `file://`、用户目录和工作区绝对路径 |

当前事实的权威顺序为：源码/配置 → `PROGRESS.md`（进度与待验收）→ `docs/dev/01-technical-reference.md`（实现行为）→ `docs/user/`（使用说明）。`CHANGELOG.md` 只记录历史，不参与当前事实判定；发现冲突时修正低优先级文档并补门禁。

当前目录划分与编号分配见 [docs/INDEX.md](../../docs/INDEX.md)。

## 文件结构
```
bikepower-c/
├── AGENTS.md                 — 跨 AI 工具入口
├── PROGRESS.md               — 阶段进度 + 待完成项 + 已知限制
├── CHANGELOG.md              — 版本历史与验收记录
├── CMakeLists.txt            — 顶层工程
├── partitions.csv            — 分区表
├── sdkconfig.defaults        — 默认配置
├── main/
│   ├── app_main.c / app_state.c / app_events.h — 入口、状态机与事件
│   ├── ble_*.c/.h            — BLE 服务、配置、遥测、桥接与扫描
│   ├── button.c / led.c / board_detect.c       — 按钮、LED 与板型检测
│   ├── radio_ctrl.c / wifi_portal.c / captive_portal.c — RF、配网与 DNS
│   ├── nvs_store.c / persistent_store.c / recovery_guard.c — 持久化与恢复
│   ├── web/                  — index.html / app.css / app.js，编译时内联
│   └── bikepower_config.h    — 全局常量（引脚/阈值/UUID/版本）
├── components/bikepower_domain/ — 纯 C 领域层与 include/ 头文件（可 host 单测）
├── scripts/
│   ├── inline_static.py      — 内联门户资源并生成 main/web_index_html.h
│   ├── build_all.sh / build_all.ps1 — 双板型 release 产物构建
│   ├── flash_latest.sh / flash_latest.ps1 — 编译并烧录当前固件
│   ├── dev.ps1 / dev_workflow.ps1 — 开发入口与 Python 工具包装
│   ├── idf_common.psm1 / setup_windows.ps1 — Windows ESP-IDF 辅助
│   └── tools/                — 质量门禁、发布、站点生成、验收与文档同步
├── tools/web/
│   ├── ble-monitor.html      — Pages 工具台与移动使用手册
│   ├── flash-session.js / flash-dialog.js — 网页刷写生命周期
│   ├── pages-experience.* / operation-demos.* / phone-operation-demos.* — 页面体验与演示
│   ├── ble-compatibility* / device-status.* / device-telemetry.js — 诊断与状态
│   ├── usage-demo*.mp4 / poster*.jpg — 主题自适应演示视频
│   └── vendor/esp-web-tools-10.4.0/ — 固定版本网页刷写依赖
├── tests/
│   ├── test_*_browser.cjs / test_*.cjs — Node 与 Playwright 网页回归
│   ├── check_*.py            — 常量、BLE 监控与 GitHub 工作流门禁
│   ├── test_*.py             — 站点生成、Skill 与维护工具回归
│   ├── fixtures/             — 协议与骑行统计基准
│   ├── mock_server.py        — 手机配置页离线模拟接口
│   └── web-flash/            — Node 测试依赖与锁文件
├── test/                     — C host 单测与测试桩
├── docs/                     — 当前有效文档（docs/<category>/NN-kebab-case.md）
│   ├── INDEX.md              — 文档索引（根目录，不编号）
│   ├── user/                 — 01 快速上手、02 用户手册、03 硬件指南、04 离线手机手册
│   ├── dev/                  — 01 技术参考、02 固件安全、03 事实摘要、04 门禁与 05-09 诊断记录
│   └── images/               — 配图
├── .trae/
│   ├── rules/                — 项目、编码、硬件、RF 与领域规则
│   ├── memory/project-context.md — 长期偏好与已验证决策
│   └── skills/bikepower-flash/ — 随 Pages 发布的自动刷写 Skill
└── .github/workflows/        — CI 与 Pages 部署
```

## 模块依赖图
```
        app_main.c (入口/事件循环/WDT/堆监控)
            │
   ┌────────┼────────┬─────────┬──────────┬───────────┐
   │        │        │         │          │           │
button.c  led.c  app_state.c  ble_bikepower.c  bridge_runtime.c  nvs_store.c  radio_ctrl.c→wifi_portal.c
   │        │        │         │          (board_detect.c 供 button/led 取引脚)
   └────────┴───→ app_queue (Queue)
                    │
            components/bikepower_domain (power_engine/power_bridge/bridge_failover/hr_model/profile/config_store/button_logic/led_pattern)
```

## 运行时数据流
```
按钮中断 → button_task → app_queue → app_state_handle_event
                                          │
连接轮询(app_main) → APP_EVT_CONN_CHANGED ┤→ 调功/确认窗口/配网触发
                                          │→ led_set_pattern
power_engine.snapshot → ble_bikepower_set_data → BLE 通知
bridge_failover → bridge_runtime → ble_power_bridge 定向会话
                            ├→ 最近成功 NVS 提示
                            └→ 实际来源快照 → Portal / BLE 输出选择
```

## 模块互斥约束
| 约束 | 执行者 |
|------|--------|
| WiFi/BLE 射频共用 | radio_ctrl 统一管理 AP，配网 coex 共存 |
| 蓝牙优先 | app_state 长按 → 确认 → wifi_trigger |
| 配网后原地回 BLE | wifi_portal done 回调 → APP_EVT_WIFI_DONE → radio_ctrl_exit_wifi |
| 无循环依赖 | import/include 链为 DAG |

## 阶段路线（详见 PROGRESS.md）
| 阶段 | 内容 | 状态 |
|------|------|------|
| 0 | 工程骨架 | ✅ |
| 1 | BLE CPS 最小闭环 | ✅ |
| 2 | 领域层 + 五服务 + FTMS ERG | ✅ |
| 3 | 按钮 + LED + 状态机 | ✅ 代码完成（物理按钮待人工确认） |
| 4 | 配置持久化 NVS | ✅ |
| 5 | WiFi 配网（radio_ctrl + AP + HTTP） | ✅ 代码完成（配网真机流程待人工确认） |
| 6 | 稳定性与发版（WDT/coredump/老化/tag） | ✅ v3.0.0 已发版 |
| 7 | M5Stamp C3 适配（板型检测/SK6812/配网页修复） | ✅ v3.1.0 已发版 |
| 8-12 | WiFi/BLE 共存、Captive Portal、前后端分离、文档/测试梳理 | ✅ 已完成 |
| 13 | 移除 OTA + 家庭网络 + 网页端精简 | ✅ v4.0.0 代码完成（真机待确认项见 PROGRESS.md） |

## 发布流程
- 分支：GitHub Flow（main + feature/hotfix）。
- 版本号：SemVer `vMAJOR.MINOR.PATCH`，commit/tag/Release 三者一致。
- 发版前：编译通过 + 真机测试 + CHANGELOG 测试报告 + 用户手动验证并明确批准 + 打 tag + DIS 固件版本同步。
- **固件发行产物必须合并为单文件（强制）**：创建发行版时，必须用 `esptool.py merge_bin` 把 bootloader + partition-table + app 合并为单一 `.bin`，用户一次烧录即可，禁止分发分散的多个 bin 文件。
- Commit message：`<type>(<scope>): <简体中文概述>` + 逐文件正文 + `Co-authored-by: AI <ai@trae>` + `Model:`。

## PR 合并后分支清理（强制）

本规则适用于本仓库 PR 合并后的交付收尾。用户已授权自动清理满足以下条件的已合并工作分支，无需再次询问删除确认。

1. **先确认合并**：从 GitHub 核对 PR 状态为 `MERGED`，记录来源分支、来源提交、目标分支和合并提交。仅提交 PR、CI 通过或 PR 被关闭均不代表已合并。
2. **远程自动删除**：仓库必须保持 `delete_branch_on_merge=true`，由 GitHub 在 PR 合并后自动删除来源分支。若来源分支仍存在，确认其 head 与 PR 合并时的来源提交一致，再用 `git push origin --delete <branch>` 清理；合并后新增提交的同名分支必须保留。
3. **同步主分支**：执行 `git fetch --prune origin`，确认目标主分支包含合并提交。工作区干净时切回目标主分支并使用 `git merge --ff-only origin/<base>` 更新；已有未提交改动时不得覆盖、强制切换或自动丢弃。
4. **清理本地与工作区**：先保存必要的测试报告、日志和交付产物；关联 worktree 必须无 tracked/untracked 改动，再用 `git worktree remove <path>` 删除临时工作区，最后用 `git branch -d <branch>` 删除本地来源分支。未提交的待验证修复不能随工作区删除。
5. **收敛历史分支**：每次收尾同时检查本地和 origin 上遗留的已合并工作分支；核对其 PR、最新 head、有效差异与关联 worktree 后按同样流程清理，不为已交付任务长期保留临时备份分支。
6. **保留有效分支**：`main`、默认分支、受保护分支、仍有 OPEN PR 的分支、存在未合并有效提交或未提交改动的分支不自动删除。其他人的活动分支和无法确认归属的共享分支不得清理。
7. **删除失败必须如实记录**：权限或保护规则阻止删除，或 squash/rebase 合并后普通 `git branch -d` 拒绝删除时，保留分支并说明原因；不得擅自使用 `-D`、force push、reset/clean 等方式绕过检查。
8. **最终核验**：再次检查本地分支、远程 heads、worktree 和主分支状态；交付说明列出已删除分支、仍保留分支及理由。只有清理或明确记录阻断后才完成收尾，不得把未完成的清理写成已删除。

PR 合并不授权固件发版、打 tag 或删除 tag；仍遵循原有发布门禁。
