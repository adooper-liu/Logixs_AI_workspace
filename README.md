# Logixs_AI_workspace

多项目 AI 工作区。根目录下**每个一级目录是一个独立项目或功能区**，工作区级脚本、文档、归档分别集中在 `scripts/`、`docs/`、`archive/`。

## 目录结构

| 目录 | 用途 | 版本管理 |
|---|---|---|
| `SupplyChainIntel/` | 项目：供应链情报引擎（模板+脚本入 git；活数据在 `D:\Logix_supply_chain\master·inbox·profiles`） | 纳入 git |
| `ApparelGate/` | 项目：服装厂工艺体系判定引擎（R1-R11红线/W1-W14立库判据/Gate-3 代码化；Excel 仍为填数入口，详见其 README） | 纳入 git |
| `projects/` | 项目交付物归集区：**新项目一律在此建子目录**（现有：Minitab教学项目），约定见 [projects/README.md](projects/README.md) | 纳入 git |
| `ollama-tool/` | 项目：DSH 插件（Node.js ESM，为任意 DSH 会话提供 `ollama_chat` 本地模型工具） | 纳入 git |
| `tools/` | Illustrator COM 桥接工具脚本（ai-bridge / ai / com-probe / keepalive） | 纳入 git |
| `bridge/` | Illustrator 桥接运行时（requests / processed / results / heartbeat） | 不入 git（运行数据） |
| `work/` | Illustrator JSX 脚本工作区（logo / 探针 / 测试脚本） | 脚本入库，产物不入 |
| `logs/` | 运行日志输出目录（含 ACL 诊断报告等） | 不入 git |
| `scripts/` | 工作区级脚本：ollama 基准测试、DSH 配置校验等 | 纳入 git |
| `docs/` | 工作区级文档与规范 | 纳入 git |
| `archive/` | 一次性产物与临时文件，可随时清理 | 不入 git |

根目录点开头的隐藏文件（`.dsh-plugin-catalog.json`、`.video-*`）由 DSH 与插件管理，**保留原位，勿手动移动或改动**。

## 关键文档

- [CLAUDE.md](CLAUDE.md) — AI 即时规范（Claude 会话自动加载；全局层在 `C:\Users\adoop\.claude\CLAUDE.md`）
- [docs/CONVENTIONS.md](docs/CONVENTIONS.md) — 目录 / 命名 / 脚本 / 日志 / Git 规范

## 新项目接入

1. 在 `projects/` 下新建项目目录（PascalCase 命名），项目内必须有 `README.md`；项目内结构与路径基准见 `projects/README.md`
2. 更新本文件的目录结构表
3. 运行产物与日志放 `logs/` 或项目内 `output/`，并在根 `.gitignore` 补充对应规则
4. 提交首个 commit：`chore: init <项目名>`

## 已知事项

- ~~`tools/` 与 `bridge/` 中的 4 个 ps1 脚本内容重复~~ 已核实不复存在：脚本仅在 `tools/`，`bridge/` 现为纯运行时目录（2026-11-28）。
- ~~`scripts/verify_ollama_params.mjs`、`.video-rank.mjs` 内部仍引用旧工作区路径 `D:\Logix _aii`~~ 已修复（2026-11-28，全部指向 `D:\Logixs_AI_workspace`）。
- 项目总索引（解读只做一次）：`docs/项目总索引.md`，生成器 `scripts/build_project_index.py`。
