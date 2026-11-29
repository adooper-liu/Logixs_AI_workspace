# SupplyChainIntel · 供应链情报引擎

**引擎与数据分离**：引擎（模板 + 脚本）在本目录，版本化在 git；活数据（主档/收件/简报）在数据根 `D:\Logix_supply_chain\`，不入 git。当前 988 家供应商种子数据于 2026-11-27 灌入。

## 架构

```
SupplyChainIntel/（引擎，本目录，入 git）        D:\Logix_supply_chain\（数据根）
├── config.json          数据域与字段白名单          ├── 00_目录解读.md          全目录地图
├── templates/           五套模板                   ├── master\
│   ├── 一司一档简报模板.md                          │   ├── suppliers_current.csv  供应商主档（1352 行）
│   ├── 采集任务卡模板.md                            │   ├── intel.sqlite           变更历史库
│   ├── 更新与合并SOP.md                            │   ├── update_log.md          合并日志
│   ├── 字段标准.md                                  │   ├── diffs\                 干跑差异报告
│   └── 首触话术模板.md                              │   └── backup\               合并前备份（保留 10 份）
├── scripts/
│   ├── seed_from_xlsx.py   种子灌入（幂等重建）      │   └── backup\               合并前备份（保留 10 份）
│   ├── ingest_inbox.py     收件合并（干跑→应用）     ├── inbox\                   采集快照投放区
│   ├── gen_profiles.py     简报生成                  ├── profiles\<层级>\         一司一档简报（产物）
│   ├── gen_pitch.py        首触话术卡生成            │   └── 话术卡\               首触话术卡（产物）
│   ├── seed_buyers.py      Buyer 域种子灌入          └── _scan 等原业务文件
│   └── gate_alert.py       闸门与周任务预警
│       （run_gate_alert.cmd 计划任务入口；master\alerts.log 每日预警存档；
│         master\ 下另有 buyers_current.csv / buyers_intel.sqlite Buyer 主档与历史）
├── tasks/               采集任务卡（SC-xxx）
└── README.md
```

## 日常操作

```bash
cd D:\Logixs_AI_workspace\projects\SupplyChainIntel

# 种子重建（源 Excel 更新后，幂等覆盖）
python scripts/seed_from_xlsx.py

# 数据更新闭环（SOP：templates/更新与合并SOP.md）
#   1. 采集产出 snap_<域>_<日期>.csv 放 D:\Logix_supply_chain\inbox\
python scripts/ingest_inbox.py             # ① 干跑出差异报告
python scripts/ingest_inbox.py --apply     # ② 确认后合并（备份→历史库→主档→日志）
#   --file <快照> 只处理单个；--accept-new 允许写入新公司（默认只报告）

# 简报生成
python scripts/gen_profiles.py --tier S    # 按业绩层级（S/A/B/C）
python scripts/gen_profiles.py --devtier A1
python scripts/gen_profiles.py --id SL-0002
python scripts/gen_profiles.py --all

# 首触话术卡
python scripts/gen_pitch.py --group S      # S级 7 家
python scripts/gen_pitch.py --group A1B1   # 开发层级 A1+B1

# 闸门预警（已挂 Windows 计划任务 SupplyChainIntel_GateAlert：工作日 08:00 自动跑）
python scripts/gate_alert.py               # 当期预警（追加 master/alerts.log）
python scripts/gate_alert.py --all         # 13 周全时间线
python scripts/gate_alert.py --date 2026-12-22   # 模拟某天
```

## 数据域与字段白名单（config.json）

快照文件名 `snap_工商_…` 决定该文件能更新哪些字段：

| 域 | 可更新字段 | 典型采集来源 |
|---|---|---|
| 工商 | 信用代码/法人/成立/资本/规模/参保/资质/行业/风险/省市/地址 | 企业信用平台（RPA/AI web-access） |
| 业绩 | 层级/主打品类/款数/爆品/爆品率/退货率/爆品明细 | 质检主数据重导 |
| 联系 | 联系人/职务/电话/微信/地址 | 电话触达、微信添加 |
| 跟进 | 开发层级/跟进状态/首触/寄样/备注 | 90 天作战表执行回写 |

## 合并规则要点

- 名称归一化匹配（去空格/全半角括号）；非空覆盖、空值不覆盖；域外字段忽略并报告
- 每笔变更入 sqlite `history`（时间/快照/字段/旧值/新值），可回溯可回滚
- 告警：风险等级与信用代码变更、数值跳变 >50%、未匹配候选
- `--apply` 前自动备份主档（保留 10 份）

## 下一步（未实现）

- [x] 采集任务卡 SC-001：S+A 69 家工商风险月度刷新（首轮已完成：50 家风险等级回填，高 17/中 9/低 24；19 家待外采，任务卡 `tasks/SC-001_工商风险月度刷新.md`）
- [x] 首触话术生成（已完成：模板 `templates/首触话术模板.md` + `scripts/gen_pitch.py`；S 级 7 + A1/B1 18 共 25 张话术卡已产出 → `profiles/话术卡/`；A2/B2 及其余按需 `--group A2B2`）
- [x] Buyer 域（1.7 万客户主档）接入同一引擎（已完成：`scripts/seed_buyers.py` → `master/buyers_current.csv` 16,781 行 + `buyers_intel.sqlite`；分类匹配 707 家、寄样统计匹配 13,076 家；字段域 联系/分类/备注/寄样 已入 config.json，`ingest_inbox.py` 后续支持 `--domain buyers` 时复用）
- [x] 闸门预警定时任务（已完成：`scripts/gate_alert.py` + Windows 计划任务 `SupplyChainIntel_GateAlert`，工作日 08:00 自动运行，预警存档 `D:\Logix_supply_chain\master\alerts.log`；三道闸门 W4/W8/W11 + 13 周全角色任务，模拟运行已验证）
- [x] 查询 skill：自然语言 → pandas → 主档/收件库直查（已完成：用户级 skill `~/.claude/skills/supply-chain-query/`，3 个真实用例 14 项判定全过，测试记录在 `supply-chain-query-workspace/iteration-1/`；任何会话问供应商/Buyer/产业带/风险/排期问题自动触发）
