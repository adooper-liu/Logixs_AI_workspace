# 第三批（M9）接入项目
from pathlib import Path

base = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目')

# 1) tracker：M9 完成
p = base / '跟踪' / 'make_tracker.py'
t = p.read_text(encoding='utf-8')
t = t.replace("['M9', '量产爬坡与持续改进', 4, '质量经理', '', 0, '待建'],",
              "['M9', '量产爬坡与持续改进', 4, '质量经理', '', 0, '✅ 三件套'],")
p.write_text(t, encoding='utf-8')
print('tracker patched')

# 2) 章程课程范围
p2 = base / '00-项目章程.md'
s = p2.read_text(encoding='utf-8')
s = s.replace('（M0–M8 教材，M9 规划中）', '（M0–M9 全十门教材）')
p2.write_text(s, encoding='utf-8')
print('charter patched')

# 3) 评审：第三批进展与最终覆盖度
p3 = base / '评审' / 'APQP全流程教材评审.md'
r = p3.read_text(encoding='utf-8')
if '第三批已交付' not in r:
    r += """
**第三批已交付：M9 量产爬坡与持续改进。**

| 项 | 内容 | 状态 |
|---|---|---|
| M9 学员手册 | 三关口、PPM 口径、8D 深化、4M 变更、经验库、供应商管理 | ✅ |
| M9 讲师手册 | 4h 时间分配、SOP 放手反例、两份 8D 对比 | ✅ |
| M9 题库 | 10 题（含“三关口退出条件”“改写 8D”） | ✅ |
| M0 课程地图 | 由七节课更新为十节课（PPT/讲稿/手册同步） | ✅ |

**覆盖度变化**：阶段 5 约 50%→**80%**；总体约 **60%→75%**。

**当前覆盖度**：阶段 1 ≈75%、阶段 2 ≈70%、阶段 3 ≈85%、阶段 4 ≈90%、阶段 5 ≈80%。

**剩余缺口（不影响开课，影响“审核级深度”）**：
1. M1 加深：偏倚/线性/稳定性/属性一致性（Kappa）；
2. M2 加深：计数型控制图（P/U/C）；
3. 试点落地：所有教材仍需用真实数据跑一遍（当前为模拟数据）。
"""
    p3.write_text(r, encoding='utf-8')
print('review updated')
