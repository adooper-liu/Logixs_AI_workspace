# 更新与合并 SOP（供应商域）

> 数据的活性来自固定流程，不靠记忆。任何数据更新都走本 SOP。

## 目录约定（D:\Logix_supply_chain）

| 目录/文件 | 用途 |
|---|---|
| `master/suppliers_current.csv` | 供应商主档（当前唯一有效状态，UTF-8-BOM） |
| `master/intel.sqlite` | 变更历史库（谁在何时把什么字段从 A 改成 B） |
| `master/diffs/` | 每次合并的差异报告 |
| `master/update_log.md` | 合并日志（追加式） |
| `inbox/` | 采集快照投放区（`snap_<域>_<日期>.csv/xlsx`） |
| `profiles/` | 生成的一司一档简报（产物，可随时重生成） |

## 标准流程

```
采集产出（按采集任务卡）
   │  snap_<域>_<日期>.csv → inbox/
   ▼
① 干跑：python scripts/ingest_inbox.py            → 生成差异报告，不改数据
   ▼
② 人工确认差异报告（重点：数值跳变>50%、风险等级变化、同名不同主体）
   ▼
③ 合并：python scripts/ingest_inbox.py --apply    → 写历史库 + 更新主档 + 记日志
   ▼
④ 重生成受影响简报：python scripts/gen_profiles.py --id SL-xxxx（或 --tier S）
   ▼
⑤ 在对应采集任务卡登记运行记录
```

## 合并规则（ingest_inbox.py 已实现）

1. **匹配**：按「企业名称」归一化匹配（去空格、统一全半角括号）；快照行无匹配 → 列入「新增」候选，确认后分配新供应商ID（SL-####）。
2. **字段白名单**：快照文件名中的数据域决定可更新字段（config.json `field_groups`），域外字段一律忽略并列入报告。
3. **非空覆盖**：新值为空不覆盖旧值；新值与旧值相同跳过。
4. **历史留存**：每次实际变更写入 intel.sqlite `history` 表（时间、快照名、供应商、字段、旧值、新值），可回溯可回滚。
5. **告警项**（报告中标 ⚠️）：风险等级变化；数值字段跳变 >50%；同一名称匹配到多个主档行。
6. **防呆**：`--apply` 不带时永不写盘；主档写入前先备份到 `master/backup/`（保留最近 10 份）。

## 冲突处理

- 同名不同信用代码 → 在差异报告「冲突」区列出，人工裁决后在快照中改名区分，重新干跑。
- 快照间同一字段两个新值 → 以快照文件名日期新者优先，两值均记入历史。

## 回滚

任一快照合并出错：向 AI 说明快照文件名，由 intel.sqlite `history` 表按快照名反向生成回滚 CSV，覆盖前同样先备份。

## 简报生成

- `python scripts/gen_profiles.py --tier S`（S/A/B 分层批量）｜ `--id SL-0001`（单家）｜ `--all`
- 产物写入 `profiles/<层级>/`，并刷新 `profiles/_index.md`；简报是产物不是数据源，**勿手改**，人工洞察写进主档「备注」或任务卡。
