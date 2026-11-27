# 生成《试讲观察表》（模板 + 示例）
import subprocess, sys
try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.utils import get_column_letter
except ImportError:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'openpyxl'])
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.utils import get_column_letter

from pathlib import Path

OUT = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\课程\试讲观察表.xlsx')
OUT.parent.mkdir(parents=True, exist_ok=True)

NAVY = '1F4E79'
YELLOW = 'FFF2CC'; GREY = 'F2F2F2'; GREEN = 'C6EFCE'; RED = 'FFC7CE'; ORANGE = 'FFEB9C'
thin = Side(style='thin', color='BFBFBF')
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HFONT = Font(color='FFFFFF', bold=True, size=10)
HFILL = PatternFill('solid', fgColor=NAVY)
INPUTFILL = PatternFill('solid', fgColor=YELLOW)
CALCFILL = PatternFill('solid', fgColor=GREY)


def title(ws, row, text, ncols=7):
    ws.cell(row=row, column=1, value=text).font = Font(bold=True, size=14, color=NAVY)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    ws.row_dimensions[row].height = 24


def header(ws, row, cols, widths=None):
    for i, c in enumerate(cols, start=1):
        cell = ws.cell(row=row, column=i, value=c)
        cell.fill = HFILL; cell.font = HFONT
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[row].height = 30
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w


def box(ws, r1, c1, r2, c2):
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            ws.cell(row=r, column=c).border = BORDER


def notes(ws, ttl, lines, width=110):
    title(ws, 1, ttl, 6)
    for i, t in enumerate(lines, start=2):
        ws.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True, vertical='top')
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=6)
        ws.row_dimensions[i].height = 28 if t else 8
    ws.column_dimensions['A'].width = width


wb = Workbook()

# ---------------- 说明 ----------------
ws = wb.active; ws.title = '说明'
notes(ws, '试讲观察表 · 使用说明', [
    '',
    '用途：首次试讲（或每次新讲师）时，由观察员记录“哪里超时、哪里学员动手失败、哪里提问没人答”，作为教材与讲稿修订依据。',
    '',
    '填写顺序：',
    '1. 「基本信息」填模块、日期、讲师、观察员、学员人数。',
    '2. 「分段计时」按议程逐段记录计划与实际分钟，自动判断超时/偏快。',
    '3. 「动手失败」每出现一次记录一行：任务、现象、可能原因、现场处理、是否需改教材。',
    '4. 「提问记录」每个提问一行：预期反应 vs 实际反应，标出无人应答的原因。',
    '5. 「评分与汇总」给 5 项打分，系统自动汇总超时数、失败数、无人应答率与修订建议。',
    '6. 「改进清单」把要改的东西落到责任人。',
    '',
    '观察原则：',
    '· 只记录事实与现象，不评价讲师个人（“学员卡在第 3 步”而非“讲得不好”）。',
    '· 超时 >10 分钟才算超时；5 分钟内波动属正常。',
    '· 提问无人应答，先看是问题太宽泛、没铺垫，还是没点名——原因不同，改法不同。',
    '· 一次试讲记录 5–8 条具体问题即可，不要追求全。',
])

# ---------------- 基本信息 ----------------
ws = wb.create_sheet('基本信息')
title(ws, 1, '试讲基本信息', 4)
header(ws, 2, ['项目', '内容', '项目', '内容'], [18, 32, 18, 32])
rows = [
    ('模块', 'M1', '试讲日期', ''),
    ('讲师', '', '观察员', ''),
    ('学员人数', '', '学员构成', ''),
    ('场地', '', '试讲轮次', '首次试讲'),
]
r = 3
for a, b, c, d in rows:
    ws.cell(row=r, column=1, value=a).font = Font(bold=True)
    ws.cell(row=r, column=2, value=b).fill = INPUTFILL
    ws.cell(row=r, column=3, value=c).font = Font(bold=True)
    ws.cell(row=r, column=4, value=d).fill = INPUTFILL
    r += 1
box(ws, 2, 1, r - 1, 4)
dv_mod = DataValidation(type='list', formula1='"M0,M1,M2,M3,M4,M5,M6"', allow_blank=True)
dv_round = DataValidation(type='list', formula1='"首次试讲,复讲,正式课"', allow_blank=True)
ws.add_data_validation(dv_mod); dv_mod.add('B3')
ws.add_data_validation(dv_round); dv_round.add('D6')

# ---------------- 分段计时 ----------------
ws = wb.create_sheet('分段计时')
title(ws, 1, '分段计时（超时 >10 分钟才算超时）', 7)
header(ws, 2, ['时段', '环节', '计划(分)', '实际(分)', '偏差(分)', '状态', '观察记录'],
       [12, 26, 10, 10, 10, 10, 40])
agenda = [
    ('0:00', '开场：真实案例', 10),
    ('0:10', '数据基础（类型/子组/追溯）', 20),
    ('0:30', '导入与检查（演示）', 30),
    ('1:00', '测量系统原理', 40),
    ('2:00', 'GR&R 实操（跟做）', 60),
    ('3:00', '读结果三步法', 40),
    ('3:40', '改进行动 + 判断题', 20),
]
for i, (t, name, plan) in enumerate(agenda, start=3):
    ws.cell(row=i, column=1, value=t).alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=2, value=name)
    ws.cell(row=i, column=3, value=plan).alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=4).fill = INPUTFILL
    ws.cell(row=i, column=5, value=f'=IF(D{i}="","",D{i}-C{i})').fill = CALCFILL
    ws.cell(row=i, column=6, value=f'=IF(D{i}="","",IF(E{i}>10,"超时",IF(E{i}<-10,"偏快","正常")))').fill = CALCFILL
    ws.cell(row=i, column=7).fill = INPUTFILL
last = 2 + len(agenda)
tot = last + 1
ws.cell(row=tot, column=2, value='合计').font = Font(bold=True)
ws.cell(row=tot, column=3, value=f'=SUM(C3:C{last})').fill = CALCFILL
ws.cell(row=tot, column=4, value=f'=IF(COUNT(D3:D{last})=0,"",SUM(D3:D{last}))').fill = CALCFILL
ws.cell(row=tot, column=5, value=f'=IF(D{tot}="","",D{tot}-C{tot})').fill = CALCFILL
ws.cell(row=tot, column=6, value=f'=COUNTIF(F3:F{last},"超时")').fill = CALCFILL
ws.cell(row=tot, column=7, value='（超时环节数）').font = Font(size=9, color='808080')
box(ws, 2, 1, tot, 7)
ws.conditional_formatting.add(f'F3:F{last}', CellIsRule(operator='equal', formula=['"超时"'], fill=PatternFill('solid', fgColor=RED)))
ws.conditional_formatting.add(f'F3:F{last}', CellIsRule(operator='equal', formula=['"正常"'], fill=PatternFill('solid', fgColor=GREEN)))
ws.conditional_formatting.add(f'F3:F{last}', CellIsRule(operator='equal', formula=['"偏快"'], fill=PatternFill('solid', fgColor=ORANGE)))

# ---------------- 动手失败 ----------------
ws = wb.create_sheet('动手失败')
title(ws, 1, '学员动手失败记录', 8)
header(ws, 2, ['#', '时间点', '学员/组', '任务', '失败现象', '可能原因', '现场处理', '是否改教材'],
       [4, 10, 12, 26, 32, 16, 28, 12])
for i in range(3, 13):
    ws.cell(row=i, column=1, value=i - 2).alignment = Alignment(horizontal='center')
    for c in range(2, 9):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 12, 8)
dv_reason = DataValidation(type='list',
    formula1='"操作不熟,步骤不清,数据问题,软件报错,时间不够,环境/设备,其他"', allow_blank=True)
dv_fix = DataValidation(type='list', formula1='"是,否,待定"', allow_blank=True)
ws.add_data_validation(dv_reason); dv_reason.add('F3:F12')
ws.add_data_validation(dv_fix); dv_fix.add('H3:H12')
ws.conditional_formatting.add('H3:H12', CellIsRule(operator='equal', formula=['"是"'], fill=PatternFill('solid', fgColor=ORANGE)))

# ---------------- 提问记录 ----------------
ws = wb.create_sheet('提问记录')
title(ws, 1, '提问与应答记录', 8)
header(ws, 2, ['#', '时间点', '提问内容', '预期反应', '实际反应', '原因分类', '改进建议', '是否改讲稿'],
       [4, 10, 30, 12, 14, 16, 30, 12])
for i in range(3, 13):
    ws.cell(row=i, column=1, value=i - 2).alignment = Alignment(horizontal='center')
    for c in range(2, 9):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 12, 8)
dv_expect = DataValidation(type='list', formula1='"能答,部分能答,答不上"', allow_blank=True)
dv_actual = DataValidation(type='list', formula1='"多人答,1人答,无人答"', allow_blank=True)
dv_cause = DataValidation(type='list',
    formula1='"问题太宽泛,难度过高,缺少铺垫,没点名,时间太紧,其他"', allow_blank=True)
ws.add_data_validation(dv_expect); dv_expect.add('D3:D12')
ws.add_data_validation(dv_actual); dv_actual.add('E3:E12')
ws.add_data_validation(dv_cause); dv_cause.add('F3:F12')
ws.conditional_formatting.add('E3:E12', CellIsRule(operator='equal', formula=['"无人答"'], fill=PatternFill('solid', fgColor=RED)))

# ---------------- 评分与汇总 ----------------
ws = wb.create_sheet('评分与汇总')
title(ws, 1, '评分与自动汇总', 6)
header(ws, 2, ['项目', '值', '说明', '', '', ''], [26, 14, 44, 8, 8, 8])

scoring = [
    ('节奏控制（1–5）', '', '整体是否拖沓或赶'),
    ('讲解清晰度（1–5）', '', '概念是否讲透'),
    ('演示效果（1–5）', '', '屏幕是否看得清、步骤是否跟得上'),
    ('互动质量（1–5）', '', '提问、点名、讨论'),
    ('学员掌握（1–5）', '', '动手完成率与判断题正确率'),
]
r = 3
for name, val, note in scoring:
    ws.cell(row=r, column=1, value=name).font = Font(bold=True)
    c = ws.cell(row=r, column=2, value=val); c.fill = INPUTFILL
    ws.cell(row=r, column=3, value=note).font = Font(size=9, color='808080')
    r += 1
ws.cell(row=r, column=1, value='平均分').font = Font(bold=True)
ws.cell(row=r, column=2, value='=IFERROR(AVERAGE(B3:B7),"")').fill = CALCFILL
ws.cell(row=r, column=2).number_format = '0.0'

r += 2
ws.cell(row=r, column=1, value='自动汇总').font = Font(bold=True, size=12, color=NAVY)
r += 1
header(ws, r, ['指标', '数值', '说明', '', '', ''], [26, 14, 44, 8, 8, 8])
summary = [
    ('超时环节数', "=COUNTIF(分段计时!F3:F9,\"超时\")", '计划偏差 >10 分钟'),
    ('总偏差（分）', "=IF(COUNT(分段计时!E3:E9)=0,\"\",SUM(分段计时!E3:E9))", '实际合计 − 计划合计'),
    ('动手失败次数', "=COUNTA(动手失败!D3:D12)", '有任务描述的行数'),
    ('其中需改教材', "=COUNTIF(动手失败!H3:H12,\"是\")", ''),
    ('提问总数', "=COUNTA(提问记录!C3:C12)", ''),
    ('无人应答数', "=COUNTIF(提问记录!E3:E12,\"无人答\")", ''),
    ('无人应答率', "=IFERROR(COUNTIF(提问记录!E3:E12,\"无人答\")/COUNTA(提问记录!C3:C12),\"\")", ''),
    ('修订建议', "=IF(OR(B12>1,B14>=3,B17>=2),\"需修订教材/讲稿\",\"可小修后复讲\")", '超时>1 或 失败≥3 或 无人应答≥2'),
]
start = r + 1
for i, (name, formula, note) in enumerate(summary, start=start):
    ws.cell(row=i, column=1, value=name).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=formula); c.fill = CALCFILL
    ws.cell(row=i, column=3, value=note).font = Font(size=9, color='808080')
box(ws, 3, 1, start + len(summary) - 1, 3)
ws.cell(row=start + 6, column=2).number_format = '0%'

# ---------------- 改进清单 ----------------
ws = wb.create_sheet('改进清单')
title(ws, 1, '修订清单（试讲后 3 天内完成）', 6)
header(ws, 2, ['#', '改进项', '类型', '责任人', '期限', '状态'], [4, 50, 16, 12, 12, 12])
for i in range(3, 13):
    ws.cell(row=i, column=1, value=i - 2).alignment = Alignment(horizontal='center')
    for c in range(2, 7):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 12, 6)
dv_type2 = DataValidation(type='list', formula1='"教材,讲稿,练习,时间安排,工具/环境"', allow_blank=True)
dv_st = DataValidation(type='list', formula1='"未开始,进行中,已完成"', allow_blank=True)
ws.add_data_validation(dv_type2); dv_type2.add('C3:C12')
ws.add_data_validation(dv_st); dv_st.add('F3:F12')

# 打印设置
for name in ['分段计时', '动手失败', '提问记录']:
    s = wb[name]
    s.page_setup.orientation = 'landscape'
    s.page_setup.fitToWidth = 1
    s.sheet_properties.pageSetUpPr.fitToPage = True

wb.save(OUT)
print('saved', OUT)

# ---------------- 示例（M1 首次试讲） ----------------
wb = load_workbook(OUT)
ws = wb['基本信息']
ws['B3'] = 'M1'; ws['D3'] = '2026-12-02'; ws['B4'] = '张工'; ws['D4'] = '项目经理'
ws['B5'] = 8; ws['D5'] = '质量 4 / 工艺 3 / 检验 1'; ws['B6'] = '二号会议室'; ws['D6'] = '首次试讲'

ws = wb['分段计时']
actual = [8, 25, 38, 35, 75, 45, 12]
notes = ['开场案例效果好，学员主动讨论',
         '概念讲得快，有 2 人皱眉',
         '导入演示顺利，但投影偏小',
         '原理部分学员反应慢，讲了两遍',
         '实操超时：3 人卡在字段映射',
         '读结果顺畅，三步步法易记',
         '判断题时间不足，只做了 2 道']
for i, (a, n) in enumerate(zip(actual, notes), start=3):
    ws.cell(row=i, column=4, value=a)
    ws.cell(row=i, column=7, value=n)

ws = wb['动手失败']
fails = [
    ('1:55', '甲组', '填 GR&R 对话框', '把“测量值”填进了部件号', '步骤不清', '讲师上前纠正，重填', '是'),
    ('2:10', '乙组', '导入 CSV', '找不到文件路径（中文目录）', '操作不熟', '改为复制到桌面再导入', '是'),
    ('2:25', '丙组', '运行 GAGERR', '报“变元太少”', '软件报错', '检查发现公差填成 0.1', '是'),
]
for i, row in enumerate(fails, start=3):
    for j, v in enumerate(row, start=2):
        ws.cell(row=i, column=j, value=v)

ws = wb['提问记录']
qs = [
    ('0:12', '子组为什么要“同条件连续”？', '能答', '多人答', '', '', '否'),
    ('0:45', '观测变异由哪两部分组成？', '部分能答', '1人答', '问题太宽泛', '改成“测量系统贡献了哪部分”', '是'),
    ('1:20', '为什么控制限不能用规格限代替？', '能答', '无人答', '缺少铺垫', '先画两张图对比，再提问', '是'),
    ('3:10', '33.57% 说明什么？', '能答', '多人答', '', '', '否'),
]
for i, row in enumerate(qs, start=3):
    for j, v in enumerate(row, start=2):
        ws.cell(row=i, column=j, value=v)

ws = wb['评分与汇总']
for i, v in enumerate([3, 4, 3, 4, 3], start=3):
    ws.cell(row=i, column=2, value=v)

ws = wb['改进清单']
items = [
    ('GR&R 对话框字段映射做成截图卡片', '教材', '张工', '2026-12-05', '未开始'),
    ('导入数据统一改为英文路径或桌面', '练习', '李工', '2026-12-05', '未开始'),
    ('原理部分增加“两张图对比”再提问', '讲稿', '张工', '2026-12-08', '未开始'),
    ('实操环节从 60 分钟调到 75 分钟', '时间安排', '项目经理', '2026-12-05', '未开始'),
]
for i, row in enumerate(items, start=3):
    for j, v in enumerate(row, start=2):
        ws.cell(row=i, column=j, value=v)

ex = OUT.with_name('试讲观察表-示例.xlsx')
wb.save(ex)
print('example saved', ex)
