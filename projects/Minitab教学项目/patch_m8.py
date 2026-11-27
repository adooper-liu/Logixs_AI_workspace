# 把 M8 / T15 接入项目各处
import re
from pathlib import Path

base = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目')

# 1) 跟踪表：课程与模板
p = base / '跟踪' / 'make_tracker.py'
t = p.read_text(encoding='utf-8')
if "'M8'" not in t:
    t = t.replace(
        "    ['M6', 'PPAP 与客户沟通', 4, '讲师A', '', 0, '✅ 三件套'],\n",
        "    ['M6', 'PPAP 与客户沟通', 4, '讲师A', '', 0, '✅ 三件套'],\n"
        "    ['M7', '策划与设计风险', 4, '质量经理', '', 0, '待建'],\n"
        "    ['M8', '过程设计与控制计划', 4, '工艺', '', 0, '✅ 三件套'],\n"
        "    ['M9', '量产爬坡与持续改进', 4, '质量经理', '', 0, '待建'],\n"
    )
if "'T15'" not in t:
    t = t.replace(
        "    ['T12', '项目复盘模板', '项目经理', '已完成', '推广/模板/T12-项目复盘.xlsx'],\n",
        "    ['T12', '项目复盘模板', '项目经理', '已完成', '推广/模板/T12-项目复盘.xlsx'],\n"
        "    ['T13', '特殊特性清单', '质量', '待建', ''],\n"
        "    ['T14', 'DFMEA/PFMEA 表', '质量', '待建', ''],\n"
        "    ['T15', '控制计划', '工艺', '已完成', '推广/模板/T15-控制计划.xlsx'],\n"
        "    ['T16', '过程流程图', '工艺', '待建', ''],\n"
    )
p.write_text(t, encoding='utf-8')
print('tracker patched')

# 2) 模板清单文档：追加 T13–T16
p2 = base / '推广' / '模板清单与复制检查表.md'
d = p2.read_text(encoding='utf-8')
if 'T15' not in d:
    d = d.replace(
        '| T12 | 项目复盘模板 | 目标/结果/差距/经验 | 项目经理 | ✅ 已建 |',
        '| T12 | 项目复盘模板 | 目标/结果/差距/经验 | 项目经理 | ✅ 已建 |\n'
        '| T13 | 特殊特性清单 | CC/SC 来源与传递 | 质量 | 待建 |\n'
        '| T14 | DFMEA/PFMEA 表 | 失效模式与现行控制 | 质量 | 待建 |\n'
        '| T15 | 控制计划 | 工序/特性/频次/控制方法/反应计划 | 工艺 | ✅ 已建 |\n'
        '| T16 | 过程流程图 | 工序流与特殊特性标注 | 工艺 | 待建 |'
    )
p2.write_text(d, encoding='utf-8')
print('template list patched')

# 3) 00 章程：课程范围
p3 = base / '00-项目章程.md'
s = p3.read_text(encoding='utf-8')
s = s.replace('（M0–M6 教材）', '（M0–M8 教材，M7/M9 规划中）')
p3.write_text(s, encoding='utf-8')
print('charter patched')

# 4) 评审报告：追加进展
p4 = base / '评审' / 'APQP全流程教材评审.md'
r = p4.read_text(encoding='utf-8')
if '## 九、进展' not in r:
    r += """
---

## 九、进展（2026-11-25 更新）

**第一批已交付：M8 过程设计与控制计划 + T15 控制计划。**

| 项 | 内容 | 状态 |
|---|---|---|
| M8 学员手册 | 流程图、PFMEA→控制计划传递、15 列含义、频次依据、六要素 | ✅ |
| M8 讲师手册 | 4h 时间分配、巡场易错、互检方法 | ✅ |
| M8 题库 | 10 题（含“六要素”“频次依据”简答） | ✅ |
| T15 控制计划 | 5 页（控制计划/抽样频次依据/反应计划库/版本记录/说明），含自检公式 | ✅ |
| T15 示例 | KN-2201 七道工序、4 个特殊特性 | ✅ |

**覆盖度变化**：阶段 3 从 25% 提升到约 **70%**（缺过程流程图模板 T16 与 PFMEA 教材）。
**仍缺**：M7（阶段 1–2）、M9（阶段 5）、T13/T14/T16。
"""
    p4.write_text(r, encoding='utf-8')
print('review updated')
