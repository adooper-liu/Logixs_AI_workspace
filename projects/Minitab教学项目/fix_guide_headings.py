# 修复模板使用说明的标题编号（去掉重复的 ##）
import re
from pathlib import Path

f = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板\模板使用说明.md')
text = f.read_text(encoding='utf-8')
parts = re.split(r'\n(?=## )', text)
preamble, sections = parts[0], parts[1:]

out = [preamble.rstrip('\n')]
for i, s in enumerate(sections, start=1):
    lines = s.split('\n', 1)
    title = lines[0]
    body = lines[1] if len(lines) > 1 else ''
    # 反复剥离 "## " 与 "N. " 前缀，直到干净
    while True:
        new = re.sub(r'^##\s*', '', title)
        new = re.sub(r'^\d+\.\s*', '', new)
        if new == title:
            break
        title = new
    out.append('## {}. {}\n{}'.format(i, title.strip(), body.rstrip('\n')))

f.write_text('\n\n'.join(out) + '\n', encoding='utf-8')
for line in f.read_text(encoding='utf-8').split('\n'):
    if line.startswith('## '):
        print(line)
