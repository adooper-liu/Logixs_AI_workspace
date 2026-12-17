# 项目结构与规范

本规范适用于 `D:\Logixs_AI_workspace` 工作区及其全部子项目。

## 1. 目录应用范围与写入规则

每个一级目录有明确的**应用范围**（谁在用、放什么）与**写入规则**（允许写/禁止写）。写文件前先对号入座，对不上就先归类。

| 目录 | 应用范围 | 允许写入 | 禁止写入 |
|---|---|---|---|
| `projects/` | **所有项目**（引擎、插件、交付型项目） | 项目源码、README、项目内文档；每个项目一个 PascalCase 子目录，内有 `README.md` | 项目外散文件；活业务数据（数据型项目放各自数据根，如 `D:\Logix_supply_chain`） |
| `scripts/` | 工作区级脚本（跨项目复用：索引、卫生检查、基准测试） | 可入 git 的脚本与配置 | 项目专属脚本（放项目内）；一次性脚本（跑完进 `archive/`）；运行产物 |
| `docs/` | 工作区级文档与规范 | CONVENTIONS、项目总索引等工作区文档 | 项目专属文档（放项目内）；数据快照；生成产物（索引由脚本重建） |
| `archive/` | 一次性产物、抓包、备份、已结束项目打包 | 带 `_YYYYMMDD` 日期后缀的临时文件与目录 | **任何需要长期引用的文件**（应入 git 或进项目）；无日期后缀的来路不明文件 |
| `logs/` | 机器输出：运行日志、诊断报告、基准结果 | 日志与机器生成文件（均不入 git） | 手写文档、源码、任何要保留的结果（升格进项目或 docs） |
| `tools/` | COM 桥接工具脚本（Illustrator：ai-bridge/ai/com-probe/keepalive；AutoCAD：cad-bridge/cad） | 桥接 ps1 工具脚本 | 运行产物、日志 |
| `bridge/` | 桥接**运行时**（机器写）：Illustrator 桥 `bridge/`（requests/processed/results/heartbeat）；AutoCAD 桥 `bridge/cad/`（同构 + tmp） | 桥接进程自动写 | 人工放置任何文件；改动机器写入的内容 |
| `work/` | Illustrator JSX 与 AutoCAD LISP 脚本工作区 | jsx/lsp 脚本（入库）与设计产物（`.ai`/png/dwg 不入库） | 与桥接无关的文件 |
| 根目录 | 仅目录与工作区入口文件 | 只允许：一级目录、`README.md`、`CLAUDE.md`、点开头工具文件（由 DSH/插件管理，勿动） | 任何散文件（**新文件落根目录视为违规，先归类再继续**） |

### 防污染要点

- **项目隔离**：项目之间互不嵌套、互不写入——A 项目的脚本/文档/产物不得写进 B 项目目录。
- **数据与代码分离**：活业务数据不入工作区（放各数据根）；工作区里只有引擎代码与模板。
- **一次性文件即弃**：临时脚本/抓包/备份带日期后缀进 `archive/`，超过 30 天且无引用可删；确认无价值直接删。
- **产物不等于资产**：日志、缓存（`__pycache__`/`node_modules`）、机器输出永远不入 git；有长期价值的输出升格为项目内文件。

## 1b. 归类速查

- 手写源码 / 脚本 → 所在项目目录内；工作区级脚本 → `scripts/`
- 一次性运行产物、抓包、备份 → `archive/`（可随时清理，不入 git）
- 运行日志 → `logs/`（或项目内 `logs/`，不入 git）
- 工作区级文档与规范 → `docs/`

## 1c. 根目录白名单

根目录只允许出现：一级目录（限下表）、`README.md`、`CLAUDE.md`（AI 即时规范，自动加载）、点开头的工具管理文件（`.gitignore` / `.editorconfig` / `.gitattributes` / `.dsh-plugin-catalog.json` / `.video-*` / `.dsh-acl`）。一级目录白名单：`projects` / `scripts` / `docs` / `tools` / `bridge` / `work` / `logs` / `archive`。**新文件落在根目录视为违规，先归类再继续。**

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
- 脚本内的绝对路径常量集中在文件头部声明，便于工作区整体迁移。

## 7. 编辑器与环境

- 全部文本文件使用 UTF-8；`.editorconfig` 统一缩进与换行（YAML/JSON/JS 2 空格，Python/PowerShell 4 空格）。
- 仓库内文本统一 LF 存储（`.gitattributes` `* text=auto`）；`.ps1`/`.bat` 固定 CRLF；Windows 检出通过 `core.autocrlf=true` 自动转换。

## 8. 代码质量门禁（2026-11-29 起，提交即强制执行）

**目标：技术债与垃圾不积累——新代码一落地就被检查，不合格进不了库。**

### 8.1 门禁构成（三层）

| 层 | 工具 | 触发时机 | 检查内容 |
|---|---|---|---|
| 配置单点 | `pyproject.toml`（ruff） | — | lint 规则、复杂度阈值、行宽 100、债务登记簿 |
| 提交钩子 | `.pre-commit-config.yaml` | 每次 `git commit` | ruff lint+autofix、大文件>500KB、合并冲突标记、行数/函数长度/密钥/JS 语法（`scripts/check_code_quality.py`） |
| 手动全量 | `pre-commit run --all-files`；`python scripts/check_code_quality.py`；`python scripts/workspace_hygiene.py` | 随时/收尾 | 同上，覆盖全仓 |

安装钩子（一次性）：`pip install pre-commit && pre-commit install`

### 8.2 硬性阈值

- **单文件 ≤ 500 行**（代码文件；超限拆分为多模块，存量最大 327 行）
- **单函数 ≤ 100 行**（Python AST 物理行；超过拆逻辑块/抽函数）
- **圈复杂度 ≤ 15**、**分支 ≤ 15**、**语句 ≤ 60**（ruff C901/PLR0912/PLR0915）
- **行宽 ≤ 100 字符**（中文字符导致字符数虚高的报告模板行，允许拆 f-string 解决）
- **禁裸 `except:`**（必须显式异常类型，网络容错除外并登记）
- **单文件 > 500KB 拦截入库**（大二进制走 `archive/` 或 NAS）
- **密钥/token 硬编码拦截**（启发式正则 + 人工评审）

### 8.3 最佳实践要求（新代码落地时执行）

- **多组件**：超阈值的 monolith 先拆再提交——引擎逻辑/IO/CLI 分离，一个模块一个职责。
- **可复用**：同构逻辑出现 ≥2 次即抽函数/常量（如文件名归一化、表格行渲染）。
- **可维护**：每项目 `README.md` 必备；规则参数进 `rules.json`/`config.json` 不硬编码；函数有 docstring。
- **可测试**：判定/计算类逻辑配自检用例（参考 `ApparelGate/engine.py selftest` 模式），改动后必须全过。

### 8.4 债务登记簿（per-file-ignores，只减不增）

存量豁免全部登记在 `pyproject.toml` 的 `[tool.ruff.lint.per-file-ignores]`，每条注明原因与整改方向。
**新增代码不得添加豁免**；存量整改后应删除对应条目（豁免数只减不增，防止债务常态化）。
