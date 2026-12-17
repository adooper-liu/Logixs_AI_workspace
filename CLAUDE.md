# Logixs_AI_workspace 工作区即时规范

完整规范见 [docs/CONVENTIONS.md](docs/CONVENTIONS.md)；目录总表与已知事项见 [README.md](README.md)。

## 目录规则

- 根目录 = 工作区，每个一级目录是一个独立项目或功能区，项目之间互不嵌套。
- 项目统一放 `projects/` 下（每个项目一个一级子目录，PascalCase，如 `projects/CrossBorderLogisticsSystem`），项目内必须有 `README.md`，并同步更新根 `README.md` 的结构表。引擎项目 SupplyChainIntel、ApparelGate、ollama-tool 已于 2026-11-29 迁入。
- 根目录禁止新增散文件：只允许一级目录、`README.md`、`CLAUDE.md` 与既有点开头工具文件（`.gitignore` / `.editorconfig` / `.gitattributes` / `.dsh-plugin-catalog.json` / `.video-*`）。新文件先归类再继续。

## 归类规则（详细应用范围与写入规则见 docs/CONVENTIONS.md 第 1 节）

- **项目隔离**：项目之间互不嵌套、互不写入；A 项目的脚本/文档/产物不得写进 B 项目。
- **数据与代码分离**：活业务数据不入工作区（放各自数据根，如 `D:\Logix_supply_chain`）。
- 手写源码 / 脚本 → 所在项目目录内；工作区级脚本 → `scripts/`；工作区级文档与规范 → `docs/`。
- 一次性运行产物、抓包、备份 → `archive/`（带 `_YYYYMMDD` 日期后缀，不入 git，超过 30 天无引用可删）。
- 运行日志、诊断报告、基准结果等机器输出 → `logs/`（不入 git）；缓存（`__pycache__`/`node_modules`）不入 git。
- `bridge/` 是桥接运行时（Illustrator 桥在根、AutoCAD 桥在 `bridge/cad/`），由桥接守护进程自动写入，人工勿放文件。守护脚本在 `tools/`（ai-bridge.ps1 / cad-bridge.ps1），需在普通 PowerShell 窗口启动（沙箱内会崩溃）。
- 根目录点开头的隐藏工具文件由 DSH 与插件管理，保留原位，勿移动或改动。

## Git

- 提交信息 Conventional Commits 简版：`feat|fix|docs|chore|refactor|test: 摘要`；`main` 为主干，分支 `feat/<主题>` / `fix/<主题>`。
- 禁止入库：密钥 / token / cookie、浏览器 profile、大二进制设计文件（`.ai` / `.psd` 等）、`node_modules`、虚拟环境。

## 其他

- 全部文本 UTF-8；缩进与换行由 `.editorconfig` / `.gitattributes` 约定。
- 脚本内的绝对路径常量集中在文件头部声明。
- **工作区卫生自检**：收尾或怀疑状态漂移时运行 `python scripts/workspace_hygiene.py`（检查根目录白名单、git 干净、总索引在位；违规退出码 1）。
