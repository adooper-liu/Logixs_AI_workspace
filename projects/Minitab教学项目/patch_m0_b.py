# 统一跟踪表文案 + 启动包加入 M0 前置材料
from pathlib import Path

base = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目')

p = base / '跟踪' / 'make_tracker.py'
t = p.read_text(encoding='utf-8')
t2 = t.replace("'学员手册/讲师手册/题库 ✅'", "'✅ 三件套'")
if t2 != t:
    p.write_text(t2, encoding='utf-8')
    print('tracker: status normalized')
else:
    print('tracker: nothing to change')

p2 = base / '02-启动包.md'
s = p2.read_text(encoding='utf-8')
s = s.replace('**会前材料（5 份）**', '**会前材料（6 份）**')
old = '4. `试点/KN-2201-试点方案.md`\n5. `课程/M1-学员手册.md`'
new = ('4. `试点/KN-2201-试点方案.md`\n'
       '5. `课程/M0-APQP学员手册.md`（前置，先讲 2 小时）\n'
       '6. `课程/M1-学员手册.md`')
if old in s:
    s = s.replace(old, new)
    p2.write_text(s, encoding='utf-8')
    print('kickoff: M0 material added')
else:
    print('kickoff: pattern not found')
