# 把 T15 加入模板使用说明（保持 T01–T12、T15 顺序）
import re
from pathlib import Path

f = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板\模板使用说明.md')
text = f.read_text(encoding='utf-8')

# 1) 总览表加一行
if 'T15 控制计划' not in text.split('## 2.')[0]:
    text = text.replace(
        '| **T12 项目复盘** | 阶段/结项复盘 | 项目经理 | 达成率、判定 |',
        '| **T12 项目复盘** | 阶段/结项复盘 | 项目经理 | 达成率、判定 |\n'
        '| **T15 控制计划** | 工序/特性/频次/控制方法/反应计划 | 工艺 | 特殊特性行自检 |'
    )

# 2) 示例表加一行
if '| T15 示例 |' not in text:
    text = text.replace(
        '| T12 示例 | Cpk 1.04→1.41、PPM 12500→4800，达成 |',
        '| T12 示例 | Cpk 1.04→1.41、PPM 12500→4800，达成 |\n'
        '| T15 示例 | KN-2201 七道工序、4 个特殊特性，自检“通过” |'
    )

# 3) 版本行
if 'v1.5' not in text:
    text = text.replace(
        '| v1.4 | 新增 T08、T09（十二件套完成） |',
        '| v1.4 | 新增 T08、T09（十二件套完成） |\n'
        '| v1.5 | 新增 T15 控制计划（补 APQP 阶段 3 缺口） |'
    )

# 4) 插入 T15 章节（在 T12 之后）
parts = re.split(r'\n(?=## )', text)
preamble, sections = parts[0], parts[1:]

t15_body = """## T15 控制计划

页签：说明 / 控制计划 / 抽样频次依据 / 反应计划库 / 版本记录。

1. 「控制计划」页先填表头（零件、客户、图纸版本、小组、日期），再按过程流程图逐工序填行。
2. 15 列：工序、设备工装、产品/过程特性、特殊特性（CC/SC/—）、规格、量具、样本、频次、控制方法、反应计划、责任人、记录。
3. 特殊特性行六要素必须齐全：规格、量具、样本、频次、控制方法、反应计划；底部自检区会自动算缺项。
4. 「抽样频次依据」页给出风险等级对应的样本与频次，防止“拍脑袋”。
5. 「反应计划库」页可直接抄写处置动作；「版本记录」页留变更痕迹。

**注意**：控制计划是阶段 3 的产出、阶段 4 的依据、量产的准则；写完必须现场执行并定期核对。"""

insert_at = None
for i, s in enumerate(sections):
    if s.startswith('## ') and 'T12' in s.split('\n', 1)[0]:
        insert_at = i + 1
        break
if insert_at is None:
    insert_at = len(sections) - 3

if not any('T15' in s.split(chr(10), 1)[0] for s in sections):
    sections.insert(insert_at, t15_body)

# 5) 重新编号
out = [preamble.rstrip('\n')]
for i, s in enumerate(sections, start=1):
    title = s.split('\n', 1)[0]
    body = s.split('\n', 1)[1] if '\n' in s else ''
    title = re.sub(r'^##\s*(?:\d+\.\s*)?', '', title)
    out.append('## {}. {}\n{}'.format(i, title, body.rstrip('\n')))

f.write_text('\n\n'.join(out) + '\n', encoding='utf-8')
print('guide updated')
for line in (Path(f)).read_text(encoding='utf-8').split('\n'):
    if line.startswith('## '):
        print(' ', line)


