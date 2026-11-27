# 修复空标题：把紧随其后的正文首行提升为标题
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

out = [preamble.rstrip('\n')]
for s in sections:
    lines = s.split('\n')
    title = clean(lines[0])
    body = lines[1:]
    # 标题为空：把正文第一个非空行当作标题
    if not title:
        idx = next((i for i, l in enumerate(body) if l.strip()), None)
        if idx is not None:
            title = clean(body[idx])
            body = body[idx + 1:]
    body_text = '\n'.join(body).strip('\n')
    out.append(('__TITLE__', title, body_text))

# 补回编号
final = [out[0]]
n = 0
for item in out[1:]:
    if isinstance(item, tuple):
        n += 1
        final.append('## {}. {}\n{}'.format(n, item[1], item[2]))
    else:
        final.append(item)

f.write_text('\n\n'.join(final) + '\n', encoding='utf-8')
for line in f.read_text(encoding='utf-8').split('\n'):
    if line.startswith('## '):
        print(line)
