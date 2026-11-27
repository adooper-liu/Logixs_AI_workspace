# 删除空章节并重新编号
import re
from pathlib import Path

f = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板\模板使用说明.md')
text = f.read_text(encoding='utf-8')
parts = re.split(r'\n(?=## )', text)
preamble, sections = parts[0], parts[1:]

def clean(title: str) -> str:
    t = title
    while True:
        new = re.sub(r'^##\s*', '', t)
        new = re.sub(r'^\d+\.\s*', '', new)
        if new == t:
            break
        t = new
    return t.strip()

kept = []
for s in sections:
    lines = s.split('\n')
    title = clean(lines[0])
    body = '\n'.join(lines[1:]).strip('\n')
    if not title and not body.strip():
        continue
    kept.append((title, body))

out = [preamble.rstrip('\n')]
for i, (title, body) in enumerate(kept, start=1):
    out.append('## {}. {}\n{}'.format(i, title, body) if body else '## {}. {}'.format(i, title))

f.write_text('\n\n'.join(out) + '\n', encoding='utf-8')
for line in f.read_text(encoding='utf-8').split('\n'):
    if line.startswith('## '):
        print(line)
