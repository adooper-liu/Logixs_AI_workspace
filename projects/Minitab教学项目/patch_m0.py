# 把 M0 前置模块接入项目各处引用
from pathlib import Path

base = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目')
edits = [
    (base / '00-项目章程.md', '（M1–M6 教材）', '（M0–M6 教材）'),
    (base / '参考资料' / 'README.md', '正式课以 M1–M6 为准', '正式课以 M0–M6 为准'),
    (base / '机制' / '统计过程管理办法.md', '| 黑带候选 | M1–M6 |', '| 黑带候选 | M0–M6 |'),
    (base / '推广' / '模板' / 'make_t07_t10_t12.py', "('项目/黑带', 'M1–M6'", "('项目/黑带', 'M0–M6'"),
    (base / '推广' / '模板' / 'make_t07_t10_t12.py', "'M1–M4、M6'", "'M0–M4、M6'"),
    (base / 'make_observation_form.py', '"M1,M2,M3,M4,M5,M6"', '"M0,M1,M2,M3,M4,M5,M6"'),
    (base / '课程' / 'M2-学员手册.md', '前置：M1 完成', '前置：M0–M1 完成'),
    (base.parent / 'README.md', '课程 6 模块完成', '课程 7 模块完成'),
]

for path, old, new in edits:
    if not path.exists():
        print('missing:', path)
        continue
    text = path.read_text(encoding='utf-8')
    if old not in text:
        print('skip (not found):', path.name, '|', old[:30])
        continue
    path.write_text(text.replace(old, new), encoding='utf-8')
    print('ok:', path.name)

# 跟踪表增加 M0 课程行
tracker = base / '跟踪' / 'make_tracker.py'
t = tracker.read_text(encoding='utf-8')
marker = "courses = [\n    ['M1', '数据与测量系统'"
m0 = "courses = [\n    ['M0', 'APQP 前置说明', 2, '质量经理', '', 0, '✅ 三件套'],\n    ['M1', '数据与测量系统'"
if marker in t and "'M0'" not in t:
    tracker.write_text(t.replace(marker, m0), encoding='utf-8')
    print('ok: tracker M0 row')
else:
    print('tracker: marker not found or already patched')
