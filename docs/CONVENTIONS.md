# 项目结构与规范

本规范适用于 `D:\Logixs_AI_workspace` 工作区及其全部子项目。

## 1. 目录规范

- 根目录 = 工作区。每个一级目录是一个独立项目或功能区，项目之间互不嵌套；既有项目（如 `SupplyChainIntel/`、`ApparelGate/`）保留原位。
- **新项目**：统一放 `projects/<项目名>/` 下，并同步更新根 `README.md` 的结构表；项目内结构与路径基准见 `projects/README.md`。
- 归类规则：
  - 手写源码 / 脚本 → 所在项目目录内；工作区级脚本 → `scripts/`
  - 一次性运行产物、抓包、备份 → `archive/`（可随时清理，不入 git）
  - 运行日志 → `logs/`（或项目内 `logs/`，不入 git）
  - 工作区级文档与规范 → `docs/`
- 根目录只允许出现：一级目录、`README.md`、`CLAUDE.md`（AI 即时规范，自动加载）、点开头的工具管理文件（`.gitignore` / `.editorconfig` / `.gitattributes` / `.dsh-plugin-catalog.json` / `.video-*`）。**新文件落在根目录视为违规，先归类再继续。**

## 2. 命名规范

| 对象 | 规则 | 示例 |
|---|---|---|
| 项目目录 | PascalCase，统一放 `projects/` 下 | `projects/CrossBorderLogisticsSystem` |
| 功能区目录 | 小写单词 | `logs`、`scripts`、`archive` |
| Python 文件 | snake_case | `bench_ollama.py` |
| JS/TS 文件 | 新文件优先 kebab-case；存量 snake_case 不强制迁移 | `validate-dsh-config.mjs` |
| Illustrator JSX | kebab-case | `logo-kit.jsx` |
| 临时 / 实验文件 | 加日期后缀 `_20261124`，或直接放 `archive/` | `probe_20261124.py` |
| 日志文件 | `<组件>-<用途>.log` | `bridge.log`、`illustrator-keepalive.log` |

## 3. 临时文件规范

- 一次性脚本跑完即归档：产物 → `archive/`，日志 → `logs/`。
- 根目录不留未归类文件。
- `archive/` 内超过 30 天且无引用的文件可直接删除。

## 4. 日志规范

- 运行日志统一进 `logs/`，不入 git。
- 诊断报告（jsonl）、基准结果等机器输出也放 `logs/`。

## 5. Git 规范

- 仓库根 = 工作区根。`.gitignore` 已排除日志、归档、运行产物与机器本地文件。
- 提交信息采用 Conventional Commits 简版：`feat|fix|docs|chore|refactor|test: 摘要`。
- 分支：`main` 为主干；功能分支 `feat/<主题>`，修复分支 `fix/<主题>`。
- **禁止入库**：密钥 / token / cookie、浏览器 profile、大二进制设计文件（`.ai` / `.psd` 等，放 `archive/` 或 NAS）、`node_modules`、虚拟环境。
- 新文件入库前，确认 `.gitignore` 已覆盖其产物类别。

## 6. 项目内规范

- 每个项目必须有自己的 `README.md`：用途、运行方式、依赖、入口命令。
- Node 项目：`package.json` 声明 `"private": true`，锁文件入库，`node_modules` 不入库。
- Python 脚本：使用 venv / conda 环境，环境目录不入库。
- 脚本内的绝对路径常量集中在文件头部声明，便于工作区整体迁移（当前已知 `D:\Logix _aii` 旧路径残留，见根 README）。

## 7. 编辑器与环境

- 全部文本文件使用 UTF-8；`.editorconfig` 统一缩进与换行（YAML/JSON/JS 2 空格，Python/PowerShell 4 空格）。
- 仓库内文本统一 LF 存储（`.gitattributes` `* text=auto`）；`.ps1`/`.bat` 固定 CRLF；Windows 检出通过 `core.autocrlf=true` 自动转换。
