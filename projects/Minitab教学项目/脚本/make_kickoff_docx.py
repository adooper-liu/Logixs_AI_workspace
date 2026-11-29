# 把 02-启动包.md 转成可打印的 Word（docx）
import re
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目')
MD = BASE / '02-启动包.md'
OUT = BASE / '02-启动包.docx'

text = MD.read_text(encoding='utf-8')
lines = text.split('\n')


def set_cell_shading(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:fill'), color)
    tcPr.append(shd)


def set_run_font(run, size=None, bold=None, mono=False, color=None):
    name = 'Consolas' if mono else 'Microsoft YaHei'
    run.font.name = name
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts'); rPr.append(rFonts)
    rFonts.set(qn('w:eastAsia'), name)
    if size: run.font.size = Pt(size)
    if bold is not None: run.bold = bold
    if color: run.font.color.rgb = color


def add_rich(paragraph, txt, size=10.5, base_bold=False):
    txt = txt.replace('`', '')
    parts = re.split(r'(\*\*[^*]+\*\*)', txt)
    for p in parts:
        if not p:
            continue
        if p.startswith('**') and p.endswith('**'):
            run = paragraph.add_run(p[2:-2]); set_run_font(run, size, True)
        else:
            run = paragraph.add_run(p); set_run_font(run, size, base_bold)


doc = Document()
sec = doc.sections[0]
sec.page_height = Cm(29.7); sec.page_width = Cm(21.0)
sec.top_margin = Cm(2); sec.bottom_margin = Cm(2)
sec.left_margin = Cm(2); sec.right_margin = Cm(2)

style = doc.styles['Normal']
style.font.name = 'Microsoft YaHei'
style.font.size = Pt(10.5)
style.element.rPr.rFonts.set(qn('w:eastAsia'), 'Microsoft YaHei')
style.paragraph_format.space_after = Pt(4)
style.paragraph_format.line_spacing = 1.25

i = 0
in_code = False
code_buf = []
table_buf = []


def flush_table():
    global table_buf
    if not table_buf:
        return
    rows = [r for r in table_buf if r.strip().startswith('|')]
    table_buf = []
    if not rows:
        return
    cells = []
    for r in rows:
        if re.match(r'^\|[\s:\-|]+\|$', r.strip()):
            continue
        parts = [c.strip() for c in r.strip().strip('|').split('|')]
        cells.append(parts)
    if not cells:
        return
    ncol = max(len(c) for c in cells)
    t = doc.add_table(rows=0, cols=ncol)
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, row in enumerate(cells):
        r = t.add_row()
        for j in range(ncol):
            cell = r.cells[j]
            val = row[j] if j < len(row) else ''
            cell.text = ''
            p = cell.paragraphs[0]
            add_rich(p, val.replace('`', ''), size=9, base_bold=(idx == 0))
            if idx == 0:
                set_cell_shading(cell, 'E7EEF7')
    doc.add_paragraph()


def flush_code():
    global code_buf
    if not code_buf:
        return
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    run = p.add_run('\n'.join(code_buf))
    set_run_font(run, size=9, mono=True)
    code_buf = []


while i < len(lines):
    line = lines[i].rstrip('\n')
    stripped = line.strip()

    if stripped.startswith('```'):
        if in_code:
            flush_code(); in_code = False
        else:
            flush_table(); in_code = True; code_buf = []
        i += 1
        continue
    if in_code:
        code_buf.append(line); i += 1; continue

    if stripped.startswith('|'):
        table_buf.append(line); i += 1; continue
    else:
        flush_table()

    if not stripped:
        i += 1; continue
    if stripped == '---':
        i += 1; continue

    if stripped.startswith('# '):
        p = doc.add_heading(level=0)
        run = p.add_run(stripped[2:]); set_run_font(run, size=18, bold=True, color=RGBColor(0x1F, 0x4E, 0x79))
        p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(8)
    elif stripped.startswith('## '):
        p = doc.add_heading(level=1)
        run = p.add_run(stripped[3:]); set_run_font(run, size=13, bold=True, color=RGBColor(0x1F, 0x4E, 0x79))
        p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(4)
    elif stripped.startswith('> '):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.4)
        add_rich(p, stripped[2:], size=9.5)
        for run in p.runs:
            run.font.color.rgb = RGBColor(0x59, 0x59, 0x59)
    elif re.match(r'^[-*] ', stripped):
        p = doc.add_paragraph(style='List Bullet')
        add_rich(p, stripped[2:])
    elif re.match(r'^\d+\.\s', stripped):
        p = doc.add_paragraph()
        add_rich(p, stripped)
    else:
        p = doc.add_paragraph()
        add_rich(p, stripped.replace('`', ''))
    i += 1

flush_table(); flush_code()
doc.save(OUT)
print('saved:', OUT)
print('paragraphs:', len(doc.paragraphs), 'tables:', len(doc.tables))

