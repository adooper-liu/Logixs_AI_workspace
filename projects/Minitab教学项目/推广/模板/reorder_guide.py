# 重排模板使用说明的章节顺序，使 T01–T12 按编号排列
import re
from pathlib import Path

f = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板\模板使用说明.md')
text = f.read_text(encoding='utf-8')

parts = re.split(r'\n(?=## )', text)
preamble, sections = parts[0], parts[1:]


def order_key(sec):
    title = sec.split('\n', 1)[0]
    m = re.search(r'T(\d{2})', title)
    if m:
        return int(m.group(1))
    if '总览' in title:
        return 0
    if '示例文件' in title:
        return 100
    if '常见错误' in title:
        return 101
    if '版本' in title:
        return 102
    return 200


sections.sort(key=order_key)

out = [preamble.rstrip('\n')]
for i, sec in enumerate(sections, start=1):
    body = sec.split('\n', 1)[1] if '\n' in sec else ''
    title = sec.split('\n', 1)[0]
    title = re.sub(r'^##\s*\d+\.\s*', '', title)
    out.append('## {}. {}\n{}'.format(i, title, body.rstrip('\n')))

f.write_text('\n\n'.join(out) + '\n', encoding='utf-8')
print('reordered:', [s.split('\n',1)[0] for s in sections])
