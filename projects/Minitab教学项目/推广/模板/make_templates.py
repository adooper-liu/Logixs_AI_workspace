# 生成 T01/T02/T04 三份可填写模板（xlsx）
# T01 数据采集表：含数据校验、自动判定、汇总统计
# T02 MSA 报告：GR&R 数据表 + 结果判定 + 报告页
# T04 能力报告：25 子组数据 + 自动算 Cp/Cpk/Pp/Ppk/PPM + 报告页
import subprocess, sys
try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import FormulaRule, CellIsRule
    from openpyxl.utils import get_column_letter
except ImportError:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'openpyxl'])
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import FormulaRule, CellIsRule
    from openpyxl.utils import get_column_letter

from pathlib import Path

ROOT = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板')
ROOT.mkdir(parents=True, exist_ok=True)

NAVY = '1F4E79'
BLUE = '2E75B6'
GREY = 'F2F2F2'
YELLOW = 'FFF2CC'
GREEN = 'E2EFDA'
RED = 'FFC7CE'
ORANGE = 'FFEB9C'

thin = Side(style='thin', color='BFBFBF')
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HFONT = Font(color='FFFFFF', bold=True, size=10)
HFILL = PatternFill('solid', fgColor=NAVY)
SUBFILL = PatternFill('solid', fgColor=BLUE)
INPUTFILL = PatternFill('solid', fgColor=YELLOW)
CALCFILL = PatternFill('solid', fgColor=GREY)


def title_row(ws, row, text, ncols=6):
    ws.cell(row=row, column=1, value=text).font = Font(bold=True, size=14, color=NAVY)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    ws.row_dimensions[row].height = 24


def header(ws, row, cols, widths=None, fill=HFILL, font=HFONT):
    for i, c in enumerate(cols, start=1):
        cell = ws.cell(row=row, column=i, value=c)
        cell.fill = fill; cell.font = font
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[row].height = 32
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w


def box(ws, r1, c1, r2, c2):
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            ws.cell(row=r, column=c).border = BORDER


# =====================================================================
# T01 数据采集表
# =====================================================================
wb = Workbook()

ws = wb.active
ws.title = '说明'
title_row(ws, 1, 'T01 数据采集表 · 使用说明', 5)
notes = [
    '',
    '用途：关键特性（CTQ）的过程数据采集，字段满足追溯与 SPC/能力分析要求。',
    '步骤：',
    '1. 在「设置」页填写零件号、特性名称、规格上下限（单位）。',
    '2. 在「采集表」页逐行录入：日期时间、件号、机台、班次、材料批、操作员、测量值。',
    '3. 判定列自动生成（超上下限显示 NG 并标红）。',
    '4. 「汇总」页自动统计 N、均值、标准差、超差数、PPM。',
    '5. 数据直接用于 Minitab（复制采集表数值列即可），或导出 CSV。',
    '',
    '注意：',
    '· 子组要求“同条件连续”，同一子组的 5 件应在同一班次、同一机台、同一材料批。',
    '· 日期时间精确到分钟；机台/班次/操作员必须如实填写，否则无法分层。',
    '· 不要删除或插入列，否则公式与校验会失效。',
    '· 规格限必须来自受控图纸或客户规范。',
]
for i, t in enumerate(notes, start=2):
    ws.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True, vertical='top')
    ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=5)
    ws.row_dimensions[i].height = 30 if t else 8
ws.column_dimensions['A'].width = 100

# 设置页
ws = wb.create_sheet('设置')
title_row(ws, 1, '基本信息与规格限', 4)
header(ws, 2, ['项目', '内容', '说明', ''], [22, 30, 44, 4])
rows = [
    ('零件号', '', '例：KN-2201'),
    ('零件名称', '', '例：转向节'),
    ('特性名称', '', '例：主销孔孔径'),
    ('单位', 'mm', '例：mm'),
    ('目标值', '', '可空'),
    ('规格下限 LSL', 29.9, '单侧规格可空'),
    ('规格上限 USL', 30.1, '单侧规格可空'),
    ('客户', '', '例：客户A（欧系）'),
    ('采集班次范围', '', '例：2026-11-01 至 2026-11-30'),
    ('采集人', '', ''),
    ('审核人', '', ''),
]
for i, (k, v, note) in enumerate(rows, start=3):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=v)
    c.fill = INPUTFILL if v == '' else CALCFILL
    c.alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=3, value=note).alignment = Alignment(wrap_text=True)
box(ws, 2, 1, 2 + len(rows), 3)
ws.freeze_panes = 'A3'

# 采集表页
ws = wb.create_sheet('采集表')
title_row(ws, 1, '过程数据采集表（关键特性）', 12)
cols = ['序号', '日期时间', '件号', '机台', '班次', '材料批', '操作员', '子组号', '测量值', '判定', '超差方向', '备注']
header(ws, 2, cols, [7, 18, 12, 10, 10, 10, 10, 9, 12, 10, 12, 26])

N = 200
for r in range(3, 3 + N):
    ws.cell(row=r, column=1, value=r - 2)          # 序号
    ws.cell(row=r, column=2, value=None).number_format = 'yyyy-mm-dd hh:mm'
    for c in [2, 3, 4, 5, 6, 7, 8, 9, 12]:
        ws.cell(row=r, column=c).fill = INPUTFILL
    ws.cell(row=r, column=10, value=f'=IF(I{r}="","",IF(OR(I{r}<设置!$B$8,I{r}>设置!$B$9),"NG","OK"))')
    ws.cell(row=r, column=11, value=f'=IF(I{r}="","",IF(I{r}>设置!$B$9,"超上限",IF(I{r}<设置!$B$8,"超下限","")))')
box(ws, 2, 1, 2 + N, 12)
ws.freeze_panes = 'C3'
ws.auto_filter.ref = f'A2:L{2 + N}'

# 校验：机台/班次/操作员 允许自由填写但给提示；测量值必须数值
dv_num = DataValidation(type='decimal', operator='between', formula1='-1E+9', formula2='1E+9',
                        allow_blank=True, errorTitle='数值无效', error='测量值必须是数字')
ws.add_data_validation(dv_num)
dv_num.add(f'I3:I{2 + N}')

dv_text = DataValidation(type='textLength', operator='lessThanOrEqual', formula1='80', allow_blank=True,
                         errorTitle='内容过长', error='请精简内容')
ws.add_data_validation(dv_text)
dv_text.add(f'L3:L{2 + N}')

# 条件格式：NG 标红
ws.conditional_formatting.add(f'J3:J{2 + N}',
    CellIsRule(operator='equal', formula=['"NG"'], fill=PatternFill('solid', fgColor=RED),
               font=Font(color='9C0006', bold=True)))
ws.conditional_formatting.add(f'J3:J{2 + N}',
    CellIsRule(operator='equal', formula=['"OK"'], fill=PatternFill('solid', fgColor=GREEN)))

# 汇总页
ws = wb.create_sheet('汇总')
title_row(ws, 1, '数据汇总（自动计算）', 4)
header(ws, 2, ['统计量', '数值', '公式来源', '说明'], [20, 16, 34, 34])
data_rng = f'采集表!I3:I{2 + N}'
summary = [
    ('样本量 N', f'=COUNT({data_rng})', 'COUNT', '非空测量值个数'),
    ('均值', f'=IFERROR(AVERAGE({data_rng}),"")', 'AVERAGE', '过程中心'),
    ('标准差（整体）', f'=IFERROR(STDEV.S({data_rng}),"")', 'STDEV.S', '用于 Ppk'),
    ('最小值', f'=IFERROR(MIN({data_rng}),"")', 'MIN', ''),
    ('最大值', f'=IFERROR(MAX({data_rng}),"")', 'MAX', ''),
    ('超上限数', f'=COUNTIFS({data_rng},">"&设置!$B$9,{data_rng},"<>")', 'COUNTIFS', ''),
    ('超下限数', f'=COUNTIFS({data_rng},"<"&设置!$B$8,{data_rng},"<>")', 'COUNTIFS', ''),
    ('不合格数', '=B8+B9', 'SUM', ''),
    ('PPM（实测）', '=IF(B3=0,"",ROUND(B10/B3*1000000,0))', '计算', '不合格数/N×1e6'),
    ('规格下限', '=设置!B8', '引用', ''),
    ('规格上限', '=设置!B9', '引用', ''),
]
for i, (k, f, src, note) in enumerate(summary, start=3):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=f)
    c.fill = CALCFILL; c.alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=3, value=src).font = Font(size=9, color='808080')
    ws.cell(row=i, column=4, value=note).alignment = Alignment(wrap_text=True)
box(ws, 2, 1, 2 + len(summary), 4)
ws.column_dimensions['B'].width = 16

wb.save(ROOT / 'T01-数据采集表.xlsx')
print('T01 saved')


# =====================================================================
# T02 MSA 报告（GR&R）
# =====================================================================
wb = Workbook()
ws = wb.active
ws.title = '说明'
title_row(ws, 1, 'T02 MSA 报告（GR&R）· 使用说明', 5)
notes = [
    '',
    '用途：量具重复性与再现性（交叉 GR&R）的采集与报告。',
    '步骤：',
    '1. 「数据」页按 3 操作员 × 10 零件 × 3 次录入（共 90 行）。',
    '   取件要求：10 个零件应覆盖公差范围（含接近上下限的件）。',
    '2. 用 Minitab 分析：GAGERR; PARTS 零件; OPERS 操作员; RESPONSE 测量值; TOLER 公差.',
    '3. 把 Minitab 结果填入「结果」页（%GRR、重复性、再现性、ndc、交互 P）。',
    '4. 「报告」页自动给出判定与结论摘要，打印签字。',
    '',
    '判定标准（AIAG MSA 第 4 版）：',
    '· %GRR < 10%：可接受',
    '· 10%–30%：有条件接受（需说明用途与风险）',
    '· > 30%：不可接受，必须改进后重测',
    '',
    '注意：%GRR 是“占公差”的比例，不要与方差分量贡献率（占总变异）混淆。',
]
for i, t in enumerate(notes, start=2):
    ws.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True, vertical='top')
    ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=5)
    ws.row_dimensions[i].height = 30 if t else 8
ws.column_dimensions['A'].width = 100

ws = wb.create_sheet('数据')
title_row(ws, 1, 'GR&R 原始数据（3 操作员 × 10 零件 × 3 次）', 6)
header(ws, 2, ['序号', '零件', '操作员', '试验', '测量值', '备注'], [8, 10, 10, 8, 12, 24])
for i in range(90):
    r = 3 + i
    ws.cell(row=r, column=1, value=i + 1)
    for c in [2, 3, 4, 5]:
        ws.cell(row=r, column=c).fill = INPUTFILL
    ws.cell(row=r, column=6).fill = INPUTFILL
box(ws, 2, 1, 92, 6)
ws.freeze_panes = 'A3'

dv_part = DataValidation(type='whole', operator='between', formula1='1', formula2='50', allow_blank=True,
                         errorTitle='零件号无效', error='零件号应为 1–50 的整数')
dv_op = DataValidation(type='whole', operator='between', formula1='1', formula2='9', allow_blank=True,
                       errorTitle='操作员无效', error='操作员应为 1–9 的整数')
dv_trial = DataValidation(type='whole', operator='between', formula1='1', formula2='5', allow_blank=True,
                          errorTitle='试验次数无效', error='试验应为 1–5')
dv_val = DataValidation(type='decimal', operator='between', formula1='-1E+9', formula2='1E+9', allow_blank=True,
                        errorTitle='数值无效', error='测量值必须是数字')
for dv, col in [(dv_part, 'B'), (dv_op, 'C'), (dv_trial, 'D'), (dv_val, 'E')]:
    ws.add_data_validation(dv)
    dv.add(f'{col}3:{col}92')

# 结果页
ws = wb.create_sheet('结果')
title_row(ws, 1, 'GR&R 结果（填入 Minitab 输出）', 4)
header(ws, 2, ['项目', '数值', '单位/口径', '说明'], [26, 16, 18, 40])
res = [
    ('过程公差', 0.2, 'mm', '图纸公差 = USL-LSL'),
    ('合计量具 R&R', '', '%公差', 'Minitab「量具评估」表'),
    ('重复性', '', '%公差', 'Repeatability'),
    ('再现性', '', '%公差', 'Reproducibility'),
    ('可区分类别数 ndc', '', '—', '建议 ≥5（用于过程控制），≥10 更好'),
    ('零件×操作员 交互 P 值', '', '—', '>0.05 说明交互不显著'),
    ('判定', '=IF(B4="","待填",IF(B4<10,"可接受",IF(B4<=30,"有条件接受","不可接受，需改进")))', '—', '自动判定'),
    ('结论摘要', '=IF(B4="","",IF(B4<10,"测量系统可接受，可用于能力研究。",IF(B4<=30,"有条件接受：需说明用途与风险，建议改进后重测。","不可接受：不得用于 PPAP 能力研究，须整改后重测。")))', '—', '自动生成'),
]
for i, (k, v, unit, note) in enumerate(res, start=3):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=v)
    c.fill = INPUTFILL if v == '' or isinstance(v, (int, float)) else CALCFILL
    c.alignment = Alignment(horizontal='center', wrap_text=True)
    ws.cell(row=i, column=3, value=unit).alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=4, value=note).alignment = Alignment(wrap_text=True)
ws.merge_cells('B9:D9')
box(ws, 2, 1, 2 + len(res), 4)

# 报告页
ws = wb.create_sheet('报告')
title_row(ws, 1, '量具 R&R 分析报告', 4)
header(ws, 2, ['项目', '内容', '', ''], [22, 50, 10, 10])
info = [
    ('报告编号', 'MSA-YYYYMMDD-001'),
    ('零件号 / 名称', ''),
    ('特性 / 量具', ''),
    ('量具编号 / 分辨率', ''),
    ('客户 / 项目', ''),
    ('分析日期 / 分析人', ''),
    ('采集条件（温度/班次）', ''),
]
for i, (k, v) in enumerate(info, start=3):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=v)
    c.fill = INPUTFILL
    ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=4)
r = 3 + len(info) + 1
ws.cell(row=r, column=1, value='结果摘要').font = Font(bold=True, size=12, color=NAVY)
vals = [
    ('过程公差', '=结果!B3'),
    ('%GRR', '=结果!B4'),
    ('重复性 %', '=结果!B5'),
    ('再现性 %', '=结果!B6'),
    ('ndc', '=结果!B7'),
    ('判定', '=结果!B9'),
]
for i, (k, f) in enumerate(vals, start=r + 1):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    ws.cell(row=i, column=2, value=f).fill = CALCFILL
r2 = r + 1 + len(vals) + 1
ws.cell(row=r2, column=1, value='结论与措施').font = Font(bold=True, size=12, color=NAVY)
ws.cell(row=r2 + 1, column=1, value='=结果!B10')
ws.merge_cells(start_row=r2 + 1, start_column=1, end_row=r2 + 4, end_column=4)
ws.cell(row=r2 + 1, column=1).alignment = Alignment(wrap_text=True, vertical='top')
ws.cell(row=r2 + 1, column=1).fill = CALCFILL
r3 = r2 + 6
for i, k in enumerate(['分析人/日期', '审核人/日期', '批准人/日期'], start=r3):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    ws.cell(row=i, column=2, value='').fill = INPUTFILL
    ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=4)
box(ws, 2, 1, r3 + 2, 4)

wb.save(ROOT / 'T02-MSA报告.xlsx')
print('T02 saved')


# =====================================================================
# T04 能力报告
# =====================================================================
wb = Workbook()
ws = wb.active
ws.title = '说明'
title_row(ws, 1, 'T04 过程能力报告 · 使用说明', 6)
notes = [
    '',
    '用途：初始/量产过程能力研究（PPAP 用），自动计算 Cp/Cpk/Pp/Ppk 与预测 PPM。',
    '步骤：',
    '1. 「设置」页填写零件、特性、规格限、子组大小。',
    '2. 「数据」页录入 25 子组 × 5 件（每行一个子组，5 列测量值）。',
    '3. 「计算」页自动给出：均值、组内σ（Rbar/d2）、整体σ、Cp/Cpk/Pp/Ppk、预测 PPM。',
    '4. 「报告」页自动套用结果，打印签字。',
    '5. 建议同时附 Minitab 生成的图形报告（CAPA 命令）作为图形证据。',
    '',
    '口径说明（与 Minitab 一致）：',
    '· Cp/Cpk 用组内标准差（Rbar/d2，d2 按子组大小查表；本表默认 n=5，d2=2.326）。',
    '· Pp/Ppk 用整体标准差（所有数据的样本标准差）。',
    '· 预测 PPM 基于正态假设，仅供参考；实际 PPM 以出货检验为准。',
    '',
    '判定（常见门槛，以客户 CSR 为准）：',
    '· 初始 PPAP：Ppk ≥ 1.67；量产：Cpk ≥ 1.33；特殊特性：常要求 ≥1.67。',
]
for i, t in enumerate(notes, start=2):
    ws.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True, vertical='top')
    ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=6)
    ws.row_dimensions[i].height = 30 if t else 8
ws.column_dimensions['A'].width = 110

# 设置
ws = wb.create_sheet('设置')
title_row(ws, 1, '基本信息与规格', 4)
header(ws, 2, ['项目', '内容', '说明', ''], [22, 26, 44, 4])
setting = [
    ('零件号', '', '例：KN-2201'),
    ('零件名称', '', '例：转向节'),
    ('特性名称', '', '例：主销孔孔径'),
    ('单位', 'mm', ''),
    ('目标值', '', '可空；填写后可算 Cpm（本表暂不算）'),
    ('规格下限 LSL', 29.9, '单侧规格可空'),
    ('规格上限 USL', 30.1, '单侧规格可空'),
    ('子组大小 n', 5, '本表按 5 设计；若不同请调整 d2'),
    ('d2 系数', 2.326, 'n=5 对应 2.326；n=4 用 2.059；n=3 用 1.693'),
    ('客户', '', ''),
    ('研究类型', '初始（PPAP）', '初始（PPAP）/ 量产监控'),
]
for i, (k, v, note) in enumerate(setting, start=3):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=v)
    c.fill = INPUTFILL if v == '' else CALCFILL
    c.alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=3, value=note).alignment = Alignment(wrap_text=True)
box(ws, 2, 1, 2 + len(setting), 3)

# 数据
ws = wb.create_sheet('数据')
title_row(ws, 1, '子组数据（25 子组 × 5 件）', 7)
header(ws, 2, ['子组号', '值1', '值2', '值3', '值4', '值5', '极差 R'], [9, 12, 12, 12, 12, 12, 11])
for i in range(25):
    r = 3 + i
    ws.cell(row=r, column=1, value=i + 1)
    for c in range(2, 7):
        ws.cell(row=r, column=c).fill = INPUTFILL
    ws.cell(row=r, column=7, value=f'=IF(COUNT(B{r}:F{r})=0,"",MAX(B{r}:F{r})-MIN(B{r}:F{r}))').fill = CALCFILL
box(ws, 2, 1, 27, 7)
ws.freeze_panes = 'B3'
dv_n = DataValidation(type='decimal', operator='between', formula1='-1E+9', formula2='1E+9', allow_blank=True,
                      errorTitle='数值无效', error='测量值必须是数字')
ws.add_data_validation(dv_n)
dv_n.add('B3:F27')

# 计算
ws = wb.create_sheet('计算')
title_row(ws, 1, '过程能力计算', 3)
header(ws, 2, ['项目', '数值', '公式/口径'], [26, 16, 52])

all_vals = '数据!B3:F27'
calc = [
    ('样本量 N', f'=COUNT({all_vals})', '所有测量值个数'),
    ('均值', f'=IFERROR(AVERAGE({all_vals}),"")', 'AVERAGE'),
    ('整体标准差 σ_overall', f'=IFERROR(STDEV.S({all_vals}),"")', 'STDEV.S（用于 Pp/Ppk）'),
    ('平均极差 Rbar', '=IFERROR(AVERAGE(数据!G3:G27),"")', '各子组极差平均'),
    ('组内标准差 σ_within', '=IFERROR(B6/设置!B11,"")', 'Rbar / d2（用于 Cp/Cpk）'),
    ('Cp', '=IFERROR((设置!B9-设置!B8)/(6*B7),"")', '(USL-LSL)/(6σ_within)'),
    ('CPU', '=IFERROR((设置!B9-B4)/(3*B7),"")', '(USL-μ)/(3σ_within)'),
    ('CPL', '=IFERROR((B4-设置!B8)/(3*B7),"")', '(μ-LSL)/(3σ_within)'),
    ('Cpk', '=IFERROR(MIN(B9,B10),"")', 'min(CPU, CPL)'),
    ('Pp', '=IFERROR((设置!B9-设置!B8)/(6*B5),"")', '(USL-LSL)/(6σ_overall)'),
    ('PPU', '=IFERROR((设置!B9-B4)/(3*B5),"")', '(USL-μ)/(3σ_overall)'),
    ('PPL', '=IFERROR((B4-设置!B8)/(3*B5),"")', '(μ-LSL)/(3σ_overall)'),
    ('Ppk', '=IFERROR(MIN(B13,B14),"")', 'min(PPU, PPL)'),
    ('预测 PPM（整体）', '=IFERROR((1-NORM.S.DIST((设置!B9-B4)/B5,TRUE)+NORM.S.DIST((设置!B8-B4)/B5,TRUE))*1000000,"")', '正态近似，两侧合计'),
    ('判定（Ppk≥1.67）', '=IF(B15="","待填",IF(B15>=1.67,"合格","不合格"))', '初始 PPAP 常用门槛'),
    ('判定（Cpk≥1.33）', '=IF(B11="","待填",IF(B11>=1.33,"合格","不合格"))', '量产常用门槛'),
]
for i, (k, f, note) in enumerate(calc, start=3):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=f)
    c.fill = CALCFILL; c.alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=3, value=note).font = Font(size=9, color='808080')
box(ws, 2, 1, 2 + len(calc), 3)
ws.column_dimensions['B'].width = 18

# 报告
ws = wb.create_sheet('报告')
title_row(ws, 1, '过程能力研究报告', 5)
header(ws, 2, ['项目', '内容', '', '', ''], [20, 40, 12, 12, 12])
info = [
    ('报告编号', 'CAPA-YYYYMMDD-001'),
    ('零件号 / 名称', ''),
    ('特性 / 单位', ''),
    ('客户 / 项目', ''),
    ('研究类型', '=设置!B13'),
    ('数据来源 / 时间段', ''),
    ('子组数 / 样本量', '=CONCATENATE("25 子组 / ",计算!B3," 件")'),
    ('分析人 / 日期', ''),
]
for i, (k, v) in enumerate(info, start=3):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=v)
    c.fill = INPUTFILL if v == '' else CALCFILL
    ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=5)

r = 3 + len(info) + 1
ws.cell(row=r, column=1, value='能力指标').font = Font(bold=True, size=12, color=NAVY)
metrics = [('Cp', '=计算!B8'), ('Cpk', '=计算!B11'), ('Pp', '=计算!B12'), ('Ppk', '=计算!B15'),
           ('预测 PPM', '=计算!B16'), ('判定（Ppk）', '=计算!B17')]
for i, (k, f) in enumerate(metrics, start=r + 1):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    ws.cell(row=i, column=2, value=f).fill = CALCFILL

r2 = r + 1 + len(metrics) + 1
ws.cell(row=r2, column=1, value='结论与措施').font = Font(bold=True, size=12, color=NAVY)
concl = ('=IF(计算!B15="","",IF(计算!B15>=1.67,"Ppk 达标，能力满足初始研究要求。",'
         'IF(计算!B11>=1.33,"Ppk 未达 1.67，但 Cpk 达 1.33；建议降波动或调中心后复测。",'
         '"能力不足：需先消除特殊原因并改进过程，再重新研究。")))')
ws.cell(row=r2 + 1, column=1, value=concl)
ws.merge_cells(start_row=r2 + 1, start_column=1, end_row=r2 + 4, end_column=5)
ws.cell(row=r2 + 1, column=1).alignment = Alignment(wrap_text=True, vertical='top')
ws.cell(row=r2 + 1, column=1).fill = CALCFILL

r3 = r2 + 6
for i, k in enumerate(['分析人/日期', '审核人/日期', '批准人/日期'], start=r3):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    ws.cell(row=i, column=2, value='').fill = INPUTFILL
    ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=5)
box(ws, 2, 1, r3 + 2, 5)

wb.save(ROOT / 'T04-能力报告.xlsx')
print('T04 saved')
print('files:', [p.name for p in ROOT.glob('*.xlsx')])


