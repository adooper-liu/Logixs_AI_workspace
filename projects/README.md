# projects 目录约定

> 根目录放**基础设施**（scripts / tools / logs / work 等）；**所有项目一律放在 `projects\<项目名>\` 下**（2026-11-29 起含引擎项目，见根 CLAUDE.md / CONVENTIONS.md），清理、归档、交接时不会和工具目录混在一起。

---

## 1. 写入规则

- 本目录**只放项目**：每个项目一个一级子目录；散文件落在这里视为违规（移入对应项目或 `archive\`）。
- 每个项目**必须有 `README.md`**（用途、结构、运行方式、状态），卫生脚本会检查。
- **项目隔离**：A 项目的脚本/文档/产物不得写进 B 项目；跨项目引用用完整路径。
- **数据与代码分离**：活业务数据不放这里（放各自数据根，如 `D:\Logix_supply_chain`）；运行日志放项目内 `logs\` 或工作区 `logs\`，不入 git。
- 项目内的临时脚本带 `_YYYYMMDD` 后缀或放项目内 `脚本\` 留档；跑完没用的直接删。

### 目录模板（交付型项目参考；引擎/插件类项目按需简化）

```
projects\<项目名>\
├── README.md                            ← 必须：用途、结构、运行方式、状态
├── 00-项目章程.md                       ← 为什么做、目标、组织、Gate（交付型项目）
├── 01-<执行计划>.md
├── 脚本\                                ← 生成脚本留档（make_*.py 等）
├── 跟踪\                                ← 跟踪表、看板
├── 参考资料\                             ← 手册、截图、历史版本
└── ...                                  ← 其余按项目性质自定（课程/试点/推广/机制等）
```

## 2. 路径基准

- 项目文档里的**相对路径**以**项目目录**为基准。
- 脚本里的绝对路径统一写成 `D:\Logixs_AI_workspace\projects\<项目名>\...`。
- 引用其他项目时用完整路径，不要用 `..\` 跨项目跳转。

## 3. 现有项目

| 项目 | 目录 | 状态 |
|---|---|---|
| Minitab 能力建设与推广（C 方案） | `projects\Minitab教学项目\` | 进行中：课程 7 模块完成、模板 12/12、试点待启动 |
| SupplyChainIntel 供应链情报引擎 | `projects\SupplyChainIntel\` | 运行中：双域主档/采集闭环/预警/查询 skill（活数据在 `D:\Logix_supply_chain`） |
| ApparelGate 工艺体系判定引擎 | `projects\ApparelGate\` | 运行中：R1-R11/W1-W14/Gate-3 代码化，7 用例自检全过（填数入口在 `D:\Logix_apparel`） |
| ollama-tool（DSH 插件） | `projects\ollama-tool\` | 运行中：pnpm link 进 DSH desktop profile，提供 `ollama_chat` 本地模型工具 |
| XuehuaMelodyVideo 旋律线页动态视频 | `projects\XuehuaMelodyVideo\` | 已交付：MP4 动态版 + 校准表成片已交客户（客户：媛） |
| MelodyLineVideoTool 旋律线视频通用工具 | `projects\MelodyLineVideoTool\` | 运行中：读谱 99/99、对位贴合率 91.92%、端到端出 MP4 已跑通 |

## 4. 新增项目怎么做

1. 建 `projects\<项目名>\`（PascalCase），先写 `README.md`。
2. 交付型项目再写 `00-项目章程.md`（范围、目标、组织、里程碑、风险）。
3. 交付物按目录模板分目录，不要堆在项目根。
4. 结束或暂停时，整体打包到工作区 `archive\`，并在本表更新状态。
