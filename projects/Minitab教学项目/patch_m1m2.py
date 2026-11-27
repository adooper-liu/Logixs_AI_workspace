# M1/M2 加深后同步跟踪表与评审
from pathlib import Path

base = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目')

# 1) 跟踪表：M1 课时 5（4+1 选学）
p = base / '跟踪' / 'make_tracker.py'
t = p.read_text(encoding='utf-8')
t = t.replace("['M1', '数据与测量系统', 4, '讲师A', '', 0, '✅ 三件套'],",
              "['M1', '数据与测量系统（4+1 选学）', 5, '讲师A', '', 0, '✅ 三件套'],")
t = t.replace("['M2', '过程稳定性', 4, '讲师A', '', 0, '✅ 三件套'],",
              "['M2', '过程稳定性（含计数型图）', 4, '讲师A', '', 0, '✅ 三件套'],")
p.write_text(t, encoding='utf-8')
print('tracker patched')

# 2) 评审：收尾说明
p2 = base / '评审' / 'APQP全流程教材评审.md'
r = p2.read_text(encoding='utf-8')
if 'M1/M2 加深已完成' not in r:
    r += """
**M1/M2 加深已完成（2026-11-25）。**

| 项 | 内容 |
|---|---|
| M1 新增第 7 节（选学 1h） | 偏倚、线性、稳定性、属性一致性（Kappa），含判定标准与 GUI 路径 |
| M2 新增第 7 节（30min） | P / U / C 计数型控制图，命令 `PCHART 不良数 样本量`、`CCHART 缺陷数` 已实测 |
| 讲师手册 | 两节均补讲法、演示、巡场易错 |
| 题库 | 各补 2 道选做题（不计分），覆盖 Kappa 判定与 P 图选择 |

**覆盖度变化**：阶段 4 约 90%→**95%**；总体约 **75%→80%**。

**结论**：课程层面已达到“可开课”标准（十门课、三件套齐全、模板 T01–T16）。
剩余工作全部属于落地：真实数据替换、试讲、试点。
"""
    p2.write_text(r, encoding='utf-8')
print('review updated')
