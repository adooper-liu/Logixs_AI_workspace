# 第二批（M7 + T13/T14/T16）接入项目
import re
from pathlib import Path

base = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目')

# ---------- 1) 跟踪表 ----------
p = base / '跟踪' / 'make_tracker.py'
t = p.read_text(encoding='utf-8')
t = t.replace(
    "    ['M7', '策划与设计风险', 4, '质量经理', '', 0, '待建'],",
    "    ['M7', '策划与设计风险', 4, '质量经理', '', 0, '✅ 三件套'],"
)
t = t.replace("['T13', '特殊特性清单', '质量', '待建', '']",
              "['T13', '特殊特性清单', '质量', '已完成', '推广/模板/T13-特殊特性清单.xlsx']")
t = t.replace("['T14', 'DFMEA/PFMEA 表', '质量', '待建', '']",
              "['T14', 'DFMEA/PFMEA 表', '质量', '已完成', '推广/模板/T14-FMEA.xlsx']")
t = t.replace("['T16', '过程流程图', '工艺', '待建', '']",
              "['T16', '过程流程图', '工艺', '已完成', '推广/模板/T16-过程流程图.xlsx']")
p.write_text(t, encoding='utf-8')
print('tracker patched')

# ---------- 2) 模板清单文档 ----------
p2 = base / '推广' / '模板清单与复制检查表.md'
d = p2.read_text(encoding='utf-8')
d = d.replace('| T13 | 特殊特性清单 | CC/SC 来源与传递 | 质量 | 待建 |',
              '| T13 | 特殊特性清单 | CC/SC 来源与传递 | 质量 | ✅ 已建 |')
d = d.replace('| T14 | DFMEA/PFMEA 表 | 失效模式与现行控制 | 质量 | 待建 |',
              '| T14 | DFMEA/PFMEA 表 | 失效模式与现行控制 | 质量 | ✅ 已建 |')
d = d.replace('| T16 | 过程流程图 | 工序流与特殊特性标注 | 工艺 | 待建 |',
              '| T16 | 过程流程图 | 工序流与特殊特性标注 | 工艺 | ✅ 已建 |')
p2.write_text(d, encoding='utf-8')
print('template list patched')

# ---------- 3) 模板使用说明 ----------
g = base / '推广' / '模板' / '模板使用说明.md'
text = g.read_text(encoding='utf-8')

# 总览表
if '**T13 特殊特性清单**' not in text.split('## 2.')[0]:
    text = text.replace(
        '| **T12 项目复盘** | 阶段/结项复盘 | 项目经理 | 达成率、判定 |',
        '| **T12 项目复盘** | 阶段/结项复盘 | 项目经理 | 达成率、判定 |\n'
        '| **T13 特殊特性清单** | CC/SC 识别与传递追踪 | 质量 | 未传递提醒 |\n'
        '| **T14 DFMEA / PFMEA** | 失效模式、S/O/D、AP | 设计/工艺 | RPN 自动算 |'
    )
if '**T16 过程流程图**' not in text.split('## 2.')[0]:
    text = text.replace(
        '| **T15 控制计划** | 工序/特性/频次/控制方法/反应计划 | 工艺 | 特殊特性行自检 |',
        '| **T15 控制计划** | 工序/特性/频次/控制方法/反应计划 | 工艺 | 特殊特性行自检 |\n'
        '| **T16 过程流程图** | 工序链与特殊特性标注 | 工艺 | 工序/检验点统计 |'
    )

# 示例表
if '| T13 示例 |' not in text:
    text = text.replace(
        '| T15 示例 | KN-2201 七道工序、4 个特殊特性，自检“通过” |',
        '| T13 示例 | KN-2201 的 5 个特性，含 CC/SC 与传递至 |\n'
        '| T14 示例 | PFMEA 3 行（精镗孔/来料），AP=H/M |\n'
        '| T15 示例 | KN-2201 七道工序、4 个特殊特性，自检“通过” |\n'
        '| T16 示例 | KN-2201 七道工序 + 一条返工回路 |'
    )

# 版本
if 'v1.6' not in text:
    text = text.replace(
        '| v1.5 | 新增 T15 控制计划（补 APQP 阶段 3 缺口） |',
        '| v1.5 | 新增 T15 控制计划（补 APQP 阶段 3 缺口） |\n'
        '| v1.6 | 新增 T13、T14、T16（补 APQP 阶段 1–3） |'
    )

sections_body = {
    'T13': """
## T13 特殊特性清单

页签：说明 / 特殊特性清单 / 汇总 / 分类判定指引。

1. 从图纸、客户 CSR、法规、DFMEA 高风险项逐条录入特性。
2. 填分类（CC/SC/—）、来源与依据（文件/条款）。
3. **「传递至」列必须填**：FMEA 编号 / 控制计划行号，否则汇总页提示“存在未传递”。
4. 汇总页自动统计 CC/SC 数量与未传递数量。
5. 「分类判定指引」页给出 CC/SC 判定标准与传递要求。

**原则**：CC 只给安全/法规相关；泛滥等于没有重点，审核必被质疑。
""",
    'T14': """
## T14 DFMEA / PFMEA

页签：说明 / DFMEA / PFMEA / 评分准则 / AP 矩阵。

1. 表头填项目、FMEA 编号、版本、小组。
2. 按“要素 → 功能 → 失效模式 → 后果 → S → 原因 → O → 预防 → 探测 → D”逐行填。
3. RPN 自动计算（S×O×D）；AP 用下拉（H/M/L），参考「AP 矩阵」页。
4. 建议措施必须落到责任人、期限，并回填措施后的 S/O/D/AP。
5. 「评分准则」页给出 S/O/D 的 1–10 判定示例。

**注意**：DFMEA 管设计失效，PFMEA 管过程失效；两者的失效模式要能对应，否则传递断链。
""",
    'T16': """
## T16 过程流程图

页签：说明 / 过程流程图 / 汇总。

1. 按实际顺序逐工序填：加工、检验、搬运、存储、返工都要列。
2. 填输入、输出、设备工装、特殊特性（CC/SC）、控制方法、记录、责任人、下一步。
3. 返工工序单独标出，并在“下一步”指回复检工序，形成回路。
4. 汇总页自动统计工序数、特殊特性工序数、检验点数、漏填下一步的工序数。

**三个常见错误**：漏清洗/去毛刺/终检；返工回路没画；特殊特性没标导致 PFMEA 漏项。
""",
}

parts = re.split(r'\n(?=## )', text)
preamble, sections = parts[0], parts[1:]

def find_idx(key):
    for i, s in enumerate(sections):
        if key in s.split('\n', 1)[0]:
            return i
    return None

if 'T13 特殊特性清单' not in [s.split('\n', 1)[0].replace('## ', '').replace('## ', '') for s in sections]:
    i15 = find_idx('T15')
    sections[i15:i15] = [sections_body['T13'], sections_body['T14']]
    i16 = find_idx('T15')
    sections.insert(i16 + 1, sections_body['T16'])

out = [preamble.rstrip('\n')]
for i, s in enumerate(sections, start=1):
    lines = s.split('\n', 1)
    title = lines[0]
    body = lines[1] if len(lines) > 1 else ''
    while True:
        new = re.sub(r'^##\s*', '', title)
        new = re.sub(r'^\d+\.\s*', '', new)
        if new == title:
            break
        title = new
    out.append('## {}. {}\n{}'.format(i, title.strip(), body.rstrip('\n')))

g.write_text('\n\n'.join(out) + '\n', encoding='utf-8')
print('guide patched')

# ---------- 4) 评审报告：第二批进展 ----------
p4 = base / '评审' / 'APQP全流程教材评审.md'
r = p4.read_text(encoding='utf-8')
if '第二批已交付' not in r:
    r += """
**第二批已交付：M7 策划与设计风险 + T13 特殊特性清单 + T14 DFMEA/PFMEA + T16 过程流程图。**

| 项 | 内容 | 状态 |
|---|---|---|
| M7 三件套 | 客户要求→特性、DFMEA 七步、DVP&R、传递链、5 个误区 | ✅ |
| T13 | CC/SC 清单 + 未传递提醒 + 判定指引 | ✅ |
| T14 | DFMEA/PFMEA 双表 + S/O/D 准则 + AP 矩阵 | ✅ |
| T16 | 工序链 + 返工回路 + 自动汇总 | ✅ |

**覆盖度变化**：阶段 1 约 20%→**75%**，阶段 2 约 10%→**70%**，阶段 3 约 70%→**85%**，总体约 **45%→60%**。
**仍缺**：M9（阶段 5 深化）、M1 的 MSA 深度（偏倚/线性/Kappa）、M2 的计数型控制图。
"""
    p4.write_text(r, encoding='utf-8')
print('review updated')

# ---------- 5) 章程课程范围 ----------
p5 = base / '00-项目章程.md'
s = p5.read_text(encoding='utf-8')
s = s.replace('（M0–M8 教材，M7/M9 规划中）', '（M0–M8 教材，M9 规划中）')
p5.write_text(s, encoding='utf-8')
print('charter patched')
