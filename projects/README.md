# projects 目录约定

> 根目录放**基础设施**（scripts / tools / logs / work 等）；**所有项目一律放在 `projects\<项目名>\` 下**（2026-11-29 起含引擎项目，见根 CLAUDE.md / CONVENTIONS.md），清理、归档、交接时不会和工具目录混在一起。

---

## 1. 目录规则

```
D:\Logixs_AI_workspace\
├── scripts\  tools\  logs\  work\  ...     ← 基础设施，不属于任何项目
├── archive\                                 ← 工作区归档区（已结束项目打包也放这里）
└── projects\
    └── <项目名>\
        ├── 00-项目章程.md                    ← 为什么做、目标、组织、Gate
        ├── 01-<执行计划>.md
        ├── 02-启动包.md / .docx
        ├── 课程\                             ← 教学材料（学员/讲师/题库）
        ├── 试点\                             ← 试点项目管理
        ├── 推广\                             ← 模板、标准、检查表
        ├── 机制\                             ← 制度与长期运行规则
        ├── 跟踪\                             ← 跟踪表、看板
        ├── 练习包\                            ← 练习数据与答案（可选）
        └── 参考资料\                          ← 手册、截图、历史版本
```

## 2. 路径基准

- 项目文档里的**相对路径**（如 `练习包\data\...`、`推广/模板/...`）以**项目目录**为基准。
- 脚本里的绝对路径统一写成 `D:\Logixs_AI_workspace\projects\<项目名>\...`。
- 引用其他项目时用完整路径，不要用 `..\` 跨项目跳转。

## 3. 现有项目

| 项目 | 目录 | 状态 |
|---|---|---|
| Minitab 能力建设与推广（C 方案） | `projects\Minitab教学项目\` | 进行中：课程 7 模块完成、模板 12/12、试点待启动 |
| SupplyChainIntel 供应链情报引擎 | `projects\SupplyChainIntel\` | 运行中：双域主档/采集闭环/预警/查询 skill（活数据在 `D:\Logix_supply_chain`） |
| ApparelGate 工艺体系判定引擎 | `projects\ApparelGate\` | 运行中：R1-R11/W1-W14/Gate-3 代码化，7 用例自检全过（填数入口在 `D:\Logix_apparel`） |
| ollama-tool（DSH 插件） | `projects\ollama-tool\` | 运行中：pnpm link 进 DSH desktop profile，提供 `ollama_chat` 本地模型工具 |

## 4. 新增项目怎么做

1. 建 `projects\<项目名>\`。
2. 先写 `00-项目章程.md`（范围、目标、组织、里程碑、风险）。
3. 交付物按上面结构分目录，不要堆在项目根。
4. 结束或暂停时，整体打包到工作区 `archive\`，并在本表更新状态。


