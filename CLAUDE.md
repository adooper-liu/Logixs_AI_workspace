# Logixs_AI_workspace 工作区即时规范

完整规范见 [docs/CONVENTIONS.md](docs/CONVENTIONS.md)；目录总表与已知事项见 [README.md](README.md)。

## 目录规则

- 根目录 = 工作区，每个一级目录是一个独立项目或功能区，项目之间互不嵌套。
- 新项目：根目录新建一级目录（PascalCase，如 `CrossBorderLogisticsSystem`），项目内必须有 `README.md`，并同步更新根 `README.md` 的结构表。
- 根目录禁止新增散文件：只允许一级目录、`README.md`、`CLAUDE.md` 与既有点开头工具文件（`.gitignore` / `.editorconfig` / `.gitattributes` / `.dsh-plugin-catalog.json` / `.video-*`）。新文件先归类再继续。

## 归类规则

- 手写源码 / 脚本 → 所在项目目录内；工作区级脚本 → `scripts/`；工作区级文档与规范 → `docs/`。
- 一次性运行产物、抓包、备份 → `archive/`（不入 git，超过 30 天无引用可删）。
- 运行日志、诊断报告、基准结果等机器输出 → `logs/`（不入 git）。
- 根目录点开头的隐藏工具文件由 DSH 与插件管理，保留原位，勿移动或改动。

## Git

- 提交信息 Conventional Commits 简版：`feat|fix|docs|chore|refactor|test: 摘要`；`main` 为主干，分支 `feat/<主题>` / `fix/<主题>`。
- 禁止入库：密钥 / token / cookie、浏览器 profile、大二进制设计文件（`.ai` / `.psd` 等）、`node_modules`、虚拟环境。

## 其他

- 全部文本 UTF-8；缩进与换行由 `.editorconfig` / `.gitattributes` 约定。
- 脚本内的绝对路径常量集中在文件头部声明；存量脚本有旧路径 `D:\Logix _aii` 残留（见根 README「已知事项」），迁移使用前先更新。
