# 把讲稿写入 PPT 备注（演讲者视图可见）
import re
from pathlib import Path
from pptx import Presentation

base = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\课程')
md = (base / 'M0-APQP-讲稿.md').read_text(encoding='utf-8')
pptx_path = base / 'M0-APQP-启动会.pptx'

# 按 "## 第 N 页" 切分
parts = re.split(r'\n## 第 (\d) 页[^\n]*\n', md)
# parts: [前言, '1', 内容, '2', 内容, ...]
pages = {}
for i in range(1, len(parts), 2):
    idx = int(parts[i])
    body = parts[i + 1]
    body = body.split(chr(10) + '## 附')[0]
    body = body.replace('**', '').replace(chr(10) + '---', '').strip()
    pages[idx] = body

prs = Presentation(str(pptx_path))
for i, slide in enumerate(prs.slides, start=1):
    if i not in pages:
        continue
    notes = slide.notes_slide.notes_text_frame
    notes.text = pages[i]
    print(f'slide {i}: notes {len(pages[i])} chars')

prs.save(str(pptx_path))
print('saved:', pptx_path)

