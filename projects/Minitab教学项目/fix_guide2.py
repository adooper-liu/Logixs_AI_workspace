# 修复使用说明中被插入段落打断的标题
import re
from pathlib import Path

f = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板\模板使用说明.md')
text = f.read_text(encoding='utf-8')

# 形如 "## 14. \nT13 特殊特性清单" → "## 14. T13 特殊特性清单"
text = re.sub(r'(?m)^## (\d+)\.\s*\n(T\d+[^\n]*)$', r'## \1. \2', text)

parts = re.split(r'\n(?=## )', text)
preamble, sections = parts[0], parts[1:]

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
    out.append('## {}. {}\n{}'.format(i, title.strip(), body.strip('\n')))

f.write_text('\n\n'.join(out) + '\n', encoding='utf-8')
for line in f.read_text(encoding='utf-8').split('\n'):
    if line.startswith('## '):
        print(line)
