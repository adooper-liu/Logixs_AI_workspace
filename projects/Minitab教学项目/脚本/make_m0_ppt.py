# 生成 M0 APQP 启动会 PPT（8 页，16:9）
from pathlib import Path
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

OUT = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\课程\M0-APQP-启动会.pptx')

NAVY = RGBColor(0x1F, 0x4E, 0x79)
BLUE = RGBColor(0x2E, 0x75, 0xB6)
LIGHT = RGBColor(0xE7, 0xEE, 0xF7)
ORANGE = RGBColor(0xED, 0x7D, 0x31)
GRAY = RGBColor(0x59, 0x59, 0x59)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x33, 0x33, 0x33)
GREEN = RGBColor(0x54, 0x8A, 0x35)

FONT = 'Microsoft YaHei'

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def set_font(run, size, bold=False, color=DARK, name=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn('a:ea'))
    if ea is None:
        ea = etree.SubElement(rPr, qn('a:ea'))
    ea.set('typeface', name)


def text(slide, left, top, width, height, content, size=18, bold=False,
         color=DARK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    lines = content.split('\n')
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(2)
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)
    return tb


def box(slide, left, top, width, height, fill=LIGHT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08):
    s = slide.shapes.add_shape(shape, Inches(left), Inches(top), Inches(width), Inches(height))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            s.adjustments[0] = radius
        except Exception:
            pass
    s.shadow.inherit = False
    return s


def shape_text(s, content, size=14, bold=False, color=DARK, align=PP_ALIGN.CENTER):
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    lines = content.split('\n')
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)


def notes(slide, txt):
    slide.notes_slide.notes_text_frame.text = txt


def kicker(slide, txt):
    text(slide, 0.8, 0.35, 8, 0.35, txt, 12, True, BLUE)


# ============ S1 封面 ============
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, fill=NAVY, shape=MSO_SHAPE.RECTANGLE)
box(s, 0.9, 2.15, 0.18, 2.6, fill=ORANGE, shape=MSO_SHAPE.RECTANGLE)
text(s, 1.3, 2.0, 10, 1.0, 'APQP 前置说明', 48, True, WHITE)
text(s, 1.3, 3.15, 10, 0.7, '知道要做什么、为什么，再学怎么做', 24, False, RGBColor(0xD6, 0xE4, 0xF0))
text(s, 1.3, 5.6, 10, 0.4, 'Minitab 能力建设与试点 · M0 · 2 小时 · 讲师：质量经理', 14, False, RGBColor(0xB4, 0xC7, 0xDB))
notes(s, '开场：不要先讲软件。先让学员知道 APQP 要什么证据，再讲 Minitab 怎么生成证据。')

# ============ S2 为什么先讲 APQP ============
s = prs.slides.add_slide(BLANK)
kicker(s, '0 · 为什么先讲 APQP')
text(s, 0.8, 0.75, 11.5, 0.8, '问题越早发现，代价越小', 30, True, NAVY)

steps = [('设计阶段', '改图纸', '几千元'), ('试产阶段', '改模具/夹具', '几万元'), ('量产后', '返工·索赔·停线', '几十万起')]
for i, (a, b, c) in enumerate(steps):
    x = 0.8 + i * 2.4
    h = 1.1 + i * 0.55
    sbox = box(s, x, 4.4 - h, 2.1, h, fill=[LIGHT, RGBColor(0xBD, 0xD7, 0xEE), RGBColor(0x9D, 0xC3, 0xE6)][i], line=NAVY)
    shape_text(sbox, f'{a}\n{b}', 13, True, NAVY)
    text(s, x, 4.55, 2.1, 0.4, c, 16, True, ORANGE, PP_ALIGN.CENTER)

box(s, 8.3, 1.7, 4.3, 2.4, fill=LIGHT, line=BLUE)
text(s, 8.6, 1.95, 3.8, 2.0,
     '「Minitab 不是算数软件，\n  它是证据生成器；\n  APQP 是证据的需求方。」',
     16, True, NAVY, spacing=1.3)
text(s, 8.3, 4.4, 4.3, 1.2, '不知道 APQP 要什么证据，\n统计就只是数字。', 15, False, GRAY, spacing=1.2)
notes(s, '提问：如果试产多花 2 天做 MSA，能省下量产的几十万吗？引出“代价前移”。')

# ============ S3 五阶段总览 ============
s = prs.slides.add_slide(BLANK)
kicker(s, '1 · APQP 五个阶段')
text(s, 0.8, 0.75, 11.5, 0.7, '从“客户要什么”到“量产稳定”', 30, True, NAVY)

phases = [
    ('1', '策划与项目定义', '明确客户要求与目标', '输出：立项 · 进度 · 特殊特性'),
    ('2', '产品设计与开发', '设计满足要求，识别失效', '输出：DFMEA · DVP · 图纸'),
    ('3', '过程设计与开发', '设计出能稳定生产的工艺', '输出：流程图 · PFMEA · 控制计划'),
    ('4', '产品与过程确认', '用数据证明能力', '输出：MSA · SPC · 能力 · PPAP'),
    ('5', '反馈、评定与纠正', '量产爬坡与持续改进', '输出：PPM · 8D · 经验教训'),
]
for i, (num, name, desc, out) in enumerate(phases):
    x = 0.5 + i * 2.47
    chev = box(s, x, 1.95, 2.4, 1.0, fill=[NAVY, BLUE, RGBColor(0x1F, 0x6F, 0xA8), RGBColor(0x2E, 0x8B, 0x8B), GREEN][i],
               shape=MSO_SHAPE.CHEVRON)
    shape_text(chev, f'{num}  {name}', 9, True, WHITE)
    box(s, x + 0.05, 3.2, 2.28, 1.55, fill=LIGHT, line=None)
    text(s, x + 0.18, 3.35, 2.0, 0.55, desc, 12, True, NAVY, PP_ALIGN.CENTER)
    text(s, x + 0.12, 3.95, 2.1, 0.7, out, 9.5, False, GRAY, PP_ALIGN.CENTER)

text(s, 0.8, 5.35, 11.7, 0.9,
     '每个阶段都有输入、输出和“放行条件”。阶段 4 是数据密集区——本课程的主战场。',
     14, False, GRAY)
notes(s, '只讲每阶段一句话，不逐条念手册。提问：你们的 PPAP 在阶段几做？')

# ============ S4 阶段 1–2 ============
s = prs.slides.add_slide(BLANK)
kicker(s, '2 · 阶段 1–2：把问题挡在设计里')
text(s, 0.8, 0.75, 11.5, 0.7, '策划与产品设计', 30, True, NAVY)

cards = [
    ('阶段 1 策划与项目定义', ['目标：明确客户要求、范围、目标',
                        '输出：立项、可行性、进度、初始特殊特性清单',
                        '关键：特殊特性（CC/SC）从第一天就要识别']),
    ('阶段 2 产品设计与开发', ['目标：设计满足要求，提前识别失效',
                        '输出：DFMEA、DVP、图纸与规范',
                        '关键：DFMEA 的失效模式要传到 PFMEA']),
]
for i, (title_, items) in enumerate(cards):
    x = 0.8 + i * 6.2
    box(s, x, 1.8, 5.6, 3.5, fill=LIGHT, line=BLUE)
    text(s, x + 0.3, 2.0, 5.0, 0.5, title_, 17, True, NAVY)
    y = 2.65
    for it in items:
        text(s, x + 0.3, y, 5.0, 0.7, '· ' + it, 12.5, False, DARK, spacing=1.15)
        y += 0.75

text(s, 0.8, 5.65, 11.7, 0.9,
     '这两个阶段决定“后面的仗好不好打”：特殊特性漏识别、DFMEA 走过场，后面 SPC 与 PPAP 都在补窟窿。',
     14, False, GRAY)
notes(s, '强调：阶段 1 的特殊特性清单，是后面控制计划与能力研究的源头。')

# ============ S5 阶段 3–4 ============
s = prs.slides.add_slide(BLANK)
kicker(s, '3 · 阶段 3–4：工艺设计与数据确认')
text(s, 0.8, 0.75, 11.5, 0.7, '过程设计与产品/过程确认', 30, True, NAVY)

box(s, 0.8, 1.75, 5.6, 3.4, fill=LIGHT, line=BLUE)
text(s, 1.05, 1.95, 5.0, 0.45, '阶段 3 过程设计与开发', 17, True, NAVY)
for i, it in enumerate(['过程流程图', 'PFMEA', '控制计划（初版）', '场地、设备、工装方案']):
    text(s, 1.05, 2.55 + i * 0.63, 5.0, 0.5, '· ' + it, 13, False, DARK)

box(s, 6.9, 1.75, 5.6, 3.4, fill=RGBColor(0xFD, 0xF2, 0xE9), line=ORANGE)
text(s, 7.15, 1.95, 5.0, 0.45, '阶段 4 产品与过程确认', 17, True, ORANGE)
for i, it in enumerate(['试生产（Run @ Rate）', 'MSA（测量系统分析）', 'SPC 与过程能力研究', 'PPAP 提交与 PSW']):
    text(s, 7.15, 2.55 + i * 0.63, 5.0, 0.5, '· ' + it, 13, False, DARK)

box(s, 0.8, 5.45, 11.7, 0.95, fill=NAVY, line=None)
text(s, 1.1, 5.6, 11.2, 0.65,
     '本课程的 M1（MSA）、M2（SPC）、M3（能力）、M6（PPAP）全部落在阶段 4。',
     15, True, WHITE, MSO_ANCHOR.MIDDLE)
notes(s, '这是全场最重要的一页：告诉学员“你们学的东西，都在阶段 4 用”。')

# ============ S6 工具位置图 ============
s = prs.slides.add_slide(BLANK)
kicker(s, '4 · 五大核心工具的位置')
text(s, 0.8, 0.75, 11.5, 0.7, '每个工具都有它的“出生阶段”', 30, True, NAVY)

# 时间轴
line_y = 2.3
# 阶段 4 高亮带（先画，作为背景）
box(s, 7.75, 1.45, 2.35, 3.95, fill=RGBColor(0xFD, 0xF2, 0xE9), line=None)
box(s, 0.7, line_y, 11.9, 0.06, fill=GRAY, shape=MSO_SHAPE.RECTANGLE)
for i in range(5):
    x = 0.7 + i * 2.4
    c = box(s, x, line_y - 0.12, 0.3, 0.3, fill=NAVY, shape=MSO_SHAPE.OVAL)
    text(s, x - 0.25, 1.5, 1.6, 0.4, f'阶段 {i+1}', 12, True, NAVY, PP_ALIGN.CENTER)

tools = [
    ['特殊特性清单'],
    ['DFMEA'],
    ['PFMEA', '控制计划（初版）'],
    ['MSA', 'SPC', '过程能力', 'PPAP'],
    ['PPM 监控', '8D', '经验教训'],
]
for i, items in enumerate(tools):
    x = 0.62 + i * 2.4
    y = 2.75
    for it in items:
        bx = box(s, x, y, 2.05, 0.55, fill=([LIGHT, LIGHT, LIGHT, WHITE, LIGHT][i]),
                 line=([BLUE, BLUE, BLUE, ORANGE, BLUE][i]))
        shape_text(bx, it, 11, i == 3, DARK if i != 3 else ORANGE)
        y += 0.63

text(s, 0.8, 5.9, 11.7, 0.6,
     '阶段 4 的工具最密集，也最容易被客户审核：MSA → SPC → 能力 → PPAP，一个都不能少。',
     13, False, GRAY)
notes(s, '让学员找自己的岗位落在哪个工具上。')

# ============ S7 顺序铁律 ============
s = prs.slides.add_slide(BLANK)
kicker(s, '5 · 顺序铁律')
text(s, 0.8, 0.75, 11.5, 0.7, 'MSA → SPC → 能力 → PPAP', 30, True, NAVY)
text(s, 0.8, 1.45, 11.7, 0.5, '像体检：先校准血压计，再测稳不稳，再判断高不高，最后开证明。', 14, False, GRAY)

chain = [('MSA', '校准尺子\n测量可信吗？'), ('SPC', '看稳不稳\n有特殊原因吗？'),
         ('能力', '判断够不够\nCpk ≥ 1.33？'), ('PPAP', '开证明\n能批准量产吗？')]
for i, (name, desc) in enumerate(chain):
    x = 0.8 + i * 3.05
    bx = box(s, x, 2.2, 2.55, 1.25, fill=[NAVY, BLUE, RGBColor(0x2E, 0x8B, 0x8B), GREEN][i], line=None)
    shape_text(bx, name, 20, True, WHITE)
    text(s, x, 3.6, 2.55, 0.9, desc, 12, False, DARK, PP_ALIGN.CENTER, spacing=1.1)
    if i < 3:
        ar = box(s, x + 2.62, 2.62, 0.35, 0.35, fill=ORANGE, shape=MSO_SHAPE.RIGHT_ARROW)
        ar.line.fill.background()

box(s, 0.8, 4.95, 11.7, 1.15, fill=RGBColor(0xFD, 0xF2, 0xE9), line=ORANGE)
text(s, 1.05, 5.08, 11.2, 0.95,
     'KN-2201 真实数据：GR&R 33.6%（尺子不准）→ 控制图未报警，但分层后机台 2 高 15%（隐患）\n'
     '→ Cpk 1.04（能力不足）→ Ppk 1.05（PPAP 不通过）。跳过任何一步，后面的数据都不作数。',
     13, False, DARK, spacing=1.25)
notes(s, '用这张案例把四个工具串起来，学员会突然明白“为什么 M1 先讲 MSA”。')

# ============ S8 课程地图 ============
s = prs.slides.add_slide(BLANK)
kicker(s, '6 · 课程地图')
text(s, 0.8, 0.75, 11.5, 0.7, '十节课，对应 APQP 的不同阶段', 30, True, NAVY)

rows = [
    ('M0', 'APQP 前置', '全程', '知道做什么、为什么'),
    ('M1', '数据与测量系统', '阶段 4 · MSA', '判断数据与尺子是否可信'),
    ('M2', '过程稳定性', '阶段 4 · SPC', '判断稳不稳、写反应计划'),
    ('M3', '过程能力', '阶段 4 · 能力', '算 Cpk/Ppk，判断中心偏还是波动'),
    ('M4', '根因分析', '阶段 4–5 · 8D', '用证据锁定根因'),
    ('M5', '实验设计 DOE', '阶段 3–5 · 优化', '找关键因子与最优参数'),
    ('M6', 'PPAP 与客户沟通', '阶段 4 · 提交', '独立准备能力包、应对审核'),
    ('M7', '策划与设计风险', '阶段 1–2', '客户要求转特性、DFMEA'),
    ('M8', '过程设计与控制计划', '阶段 3', '流程图、PFMEA、控制计划'),
    ('M9', '量产爬坡与持续改进', '阶段 5', 'PPM、8D、4M 变更、经验库'),
]
top = 1.5
col_x = [0.8, 1.7, 5.4, 8.2]
widths = [0.8, 3.6, 2.6, 4.2]
head = ['', '课程', '对应阶段', '学完能做什么']
for i, h in enumerate(head):
    bx = box(s, col_x[i], top, widths[i], 0.36, fill=NAVY, line=None)
    shape_text(bx, h, 10.5, True, WHITE)

for r, (code, name, phase, out) in enumerate(rows):
    y = top + 0.40 + r * 0.42
    fill = RGBColor(0xFD, 0xF2, 0xE9) if code == 'M0' else (LIGHT if r % 2 else WHITE)
    for i, val in enumerate([code, name, phase, out]):
        bx = box(s, col_x[i], y, widths[i], 0.4, fill=fill, line=RGBColor(0xD9, 0xE2, 0xEC))
        shape_text(bx, val, 9.5, i == 0 or code == 'M0', ORANGE if code == 'M0' else DARK,
                   PP_ALIGN.CENTER if i < 3 else PP_ALIGN.LEFT)

box(s, 0.8, 6.35, 11.7, 0.75, fill=NAVY, line=None)
text(s, 1.1, 6.45, 11.2, 0.55,
     '下一步：M1 开课（4 小时）｜ 用 KN-2201 真实数据带练 ｜ 课后 3 天内完成试讲观察表',
     14, True, WHITE, MSO_ANCHOR.MIDDLE)
notes(s, '收尾：M0 讲为什么，M1–M6 讲怎么做。约 M1 时间，发启动包。')

prs.save(OUT)
print('saved:', OUT)
print('slides:', len(prs.slides))



