# 生成 T06 8D 证据链 + T11 质量看板（含示例）
import subprocess, sys
try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.utils import get_column_letter
    from openpyxl.chart import LineChart, BarChart, Reference
except ImportError:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'openpyxl'])
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.utils import get_column_letter
    from openpyxl.chart import LineChart, BarChart, Reference

from pathlib import Path

ROOT = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板')
NAVY = '1F4E79'; BLUE = '2E75B6'
YELLOW = 'FFF2CC'; GREY = 'F2F2F2'; GREEN = 'C6EFCE'; RED = 'FFC7CE'; ORANGE = 'FFEB9C'
thin = Side(style='thin', color='BFBFBF')
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HFONT = Font(color='FFFFFF', bold=True, size=10)
HFILL = PatternFill('solid', fgColor=NAVY)
INPUTFILL = PatternFill('solid', fgColor=YELLOW)
CALCFILL = PatternFill('solid', fgColor=GREY)


def title(ws, row, text, ncols=6):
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
    title(ws, 1, ttl, 5)
    for i, t in enumerate(lines, start=2):
        ws.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True, vertical='top')
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=5)
        ws.row_dimensions[i].height = 28 if t else 8
    ws.column_dimensions['A'].width = width


# =====================================================================
# T06 8D 证据链
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes(ws, 'T06 8D 证据链 · 使用说明', [
    '',
    '用途：把 8D 的每一步与“统计证据”绑定，让根因、措施、验证都有数据支撑——索赔应诉与客户审核都靠它。',
    '',
    '核心思路：8D 不是写故事，是建证据链。',
    '  D2 问题描述 → 控制图/能力/分层统计（有多大、在哪、什么时候）',
    '  D4 根因     → 假设检验/回归/DOE（排除法与显著性）',
    '  D5 措施     → 措施前后对比（配对 t / 能力复测）',
    '  D6 验证     → 连续 3–5 批的 Cpk/PPM 趋势',
    '',
    '使用步骤：',
    '1. 「8D 主表」按 D0–D8 填写，每步都要填“证据编号”。',
    '2. 「证据索引」逐条登记：编号、类型、对应步骤、文件位置、结论、是否充分。',
    '3. 「统计证据」记录关键分析结果（方法、P 值/效应、结论），支撑 D4。',
    '4. 「围堵与验证」记录隔离范围、数量、验证方法与结果。',
    '5. 签字页由质量经理与客户 SQE 确认。',
    '',
    '注意：证据编号必须能在文件系统里找到对应文件（控制图截图、Minitab 输出、检验记录）。',
])

ws = wb.create_sheet('8D 主表')
title(ws, 1, '8D 报告（问题解决与证据链）', 7)
header(ws, 2, ['步骤', '内容', '证据编号', '责任人', '计划日期', '完成日期', '状态'],
       [10, 52, 14, 12, 12, 12, 12])
steps = [
    ('D0 应急', '客户投诉/退货受理，初步影响评估（数量、批次、风险等级）', 'EV-01'),
    ('D1 团队', '跨部门小组：质量、工艺、生产、SQE；明确组长与分工', 'EV-02'),
    ('D2 问题描述', '用 5W2H 描述：同轴度超差，客户F，260 件，2026-08 批次', 'EV-03'),
    ('D3 临时围堵', '库存/在制/在途全数隔离与 100% 分选；客户端换货', 'EV-04'),
    ('D4 根因分析', '分层+假设检验：机台2 同轴度均值 0.0364 vs 其他 0.026（P<0.001）；回归显示第 13 组后趋势上升', 'EV-05'),
    ('D5 纠正措施', '更换机台2 夹具定位面；增加换型后首件与每 2 小时巡检', 'EV-06'),
    ('D6 验证', '连续 5 批复测：Ppk 从 0.90 提升至 1.35；客户端 PPM 降至 1,800', 'EV-07'),
    ('D7 预防再发', '更新 PFMEA（新增夹具磨损失效模式）、控制计划（增加巡检频次）、作业指导书', 'EV-08'),
    ('D8 团队认可', '项目总结、经验横展至其他机台、表彰', 'EV-09'),
]
for i, (s, c, ev) in enumerate(steps, start=3):
    ws.cell(row=i, column=1, value=s).font = Font(bold=True)
    ws.cell(row=i, column=2, value=c).alignment = Alignment(wrap_text=True, vertical='top')
    ws.cell(row=i, column=3, value=ev).alignment = Alignment(horizontal='center')
    for col in [4, 5, 6, 7]:
        ws.cell(row=i, column=col).fill = INPUTFILL
box(ws, 2, 1, 2 + len(steps), 7)
ws.freeze_panes = 'A3'
dv_status = DataValidation(type='list', formula1='"未开始,进行中,已完成,已验证"', allow_blank=True)
ws.add_data_validation(dv_status); dv_status.add(f'G3:G{2+len(steps)}')
ws.conditional_formatting.add(f'G3:G{2+len(steps)}',
    CellIsRule(operator='equal', formula=['"已完成"'], fill=PatternFill('solid', fgColor=GREEN)))
ws.conditional_formatting.add(f'G3:G{2+len(steps)}',
    CellIsRule(operator='equal', formula=['"进行中"'], fill=PatternFill('solid', fgColor=ORANGE)))

ws = wb.create_sheet('证据索引')
title(ws, 1, '证据索引（把 8D 每一步与文件绑定）', 7)
header(ws, 2, ['证据编号', '证据类型', '描述', '对应步骤', '文件位置', '结论摘要', '是否充分'],
       [12, 16, 34, 12, 30, 34, 10])
evs = [
    ('EV-01', '客户投诉', '客户F 退货通知与数量清单', 'D0', r'\\fileserver\8D\KN2201\EV-01_退货通知.pdf', '260 件，8.8 万索赔', '是'),
    ('EV-02', '会议记录', '8D 启动会纪要', 'D1', r'\\fileserver\8D\KN2201\EV-02_启动会.docx', '小组与分工确认', '是'),
    ('EV-03', '数据统计', '批次追溯与缺陷分布', 'D2', r'\\fileserver\8D\KN2201\EV-03_追溯.xlsx', '集中在 2026-08 批次、机台2', '是'),
    ('EV-04', '检验记录', '库存与在制 100% 分选记录', 'D3', r'\\fileserver\8D\KN2201\EV-04_分选.xlsx', '隔离 1,240 件，拦截 37 件', '是'),
    ('EV-05', '假设检验', 'ANOVA + 回归（Minitab 输出）', 'D4', r'\\fileserver\8D\KN2201\EV-05_根因分析.pdf', '机台2 显著（P<0.001），趋势显著', '是'),
    ('EV-06', '措施记录', '夹具定位面更换与首件确认', 'D5', r'\\fileserver\8D\KN2201\EV-06_措施.docx', '更换后首件合格', '是'),
    ('EV-07', '能力报告', '复测 Ppk 1.35（连续 5 批）', 'D6', r'\\fileserver\8D\KN2201\EV-07_能力复测.pdf', '达标，PPM 降至 1,800', '是'),
    ('EV-08', '文件变更', 'PFMEA/控制计划/作业指导书修订', 'D7', r'\\fileserver\8D\KN2201\EV-08_变更.pdf', '已发布并培训', '是'),
    ('EV-09', '总结', '项目总结与横展计划', 'D8', r'\\fileserver\8D\KN2201\EV-09_总结.pptx', '横展至机台1/3', '是'),
]
for i, row in enumerate(evs, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.fill = INPUTFILL
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(evs), 7)
dv_type = DataValidation(type='list',
    formula1='"客户投诉,会议记录,数据统计,检验记录,控制图,能力报告,假设检验,回归,DOE,措施记录,文件变更,总结"',
    allow_blank=True)
dv_yn = DataValidation(type='list', formula1='"是,否,部分"', allow_blank=True)
ws.add_data_validation(dv_type); dv_type.add(f'B3:B{2+len(evs)}')
ws.add_data_validation(dv_yn); dv_yn.add(f'G3:G{2+len(evs)}')
ws.conditional_formatting.add(f'G3:G{2+len(evs)}',
    CellIsRule(operator='equal', formula=['"否"'], fill=PatternFill('solid', fgColor=RED)))

ws = wb.create_sheet('统计证据')
title(ws, 1, '统计证据（支撑 D4 根因）', 7)
header(ws, 2, ['问题特性', '分层维度', '分析方法', '关键输出', '结论', '对应证据', '备注'],
       [16, 16, 18, 26, 34, 12, 20])
stats = [
    ('同轴度', '机台', 'ANOVA', 'P<0.001；机台2 均值 0.0364 vs 0.026', '机台2 显著偏高，为主因', 'EV-05', ''),
    ('同轴度', '时间（子组）', '回归', '斜率>0，P<0.05', '第 13 组后趋势恶化', 'EV-05', '与夹具磨损吻合'),
    ('同轴度', '班次', '双样本 t', 'P=0.42', '班次无显著差异', 'EV-05', '排除班次因素'),
    ('孔径', '机台', 'ANOVA', 'P=0.002；机台3 高 0.012', '机台3 存在漂移（另一问题）', 'EV-05', '需单独立项'),
]
for i, row in enumerate(stats, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.fill = INPUTFILL
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(stats), 7)

ws = wb.create_sheet('围堵与验证')
title(ws, 1, '围堵措施与效果验证', 6)
header(ws, 2, ['阶段', '措施', '范围/数量', '验证方法', '结果', '责任人'], [10, 36, 18, 22, 26, 12])
blocks = [
    ('围堵 D3', '库存 + 在制 + 在途全数隔离', '1,240 件', '100% 同轴度检验', '拦截 37 件不合格', '检验班长'),
    ('围堵 D3', '客户端换货', '260 件', '客户确认', '已换货，客户接受', 'SQE'),
    ('措施 D5', '更换机台2 夹具定位面', '1 台', '首件 + 巡检', '首件合格', '设备'),
    ('验证 D6', '连续 5 批复测', '5 批 × 25 组', 'Ppk 复测', 'Ppk 1.35（原 0.90）', '质量工程师'),
    ('验证 D6', '客户端 PPM 跟踪', '3 个月', '客户记分卡', 'PPM 1,800（原 12,500）', '质量经理'),
]
for i, row in enumerate(blocks, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.fill = INPUTFILL
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(blocks), 6)

ws = wb.create_sheet('签字')
title(ws, 1, '确认与签字', 4)
header(ws, 2, ['角色', '姓名', '日期', '意见'], [20, 16, 14, 50])
for i, role in enumerate(['8D 组长', '质量经理', '生产经理', '客户 SQE'], start=3):
    ws.cell(row=i, column=1, value=role).font = Font(bold=True)
    for c in [2, 3, 4]:
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 6, 4)

wb.save(ROOT / 'T06-8D证据链.xlsx')
print('T06 saved')


# =====================================================================
# T11 质量看板
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes(ws, 'T11 质量看板 · 使用说明', [
    '',
    '用途：周会用的质量看板。录入每周数据，自动出 KPI 卡、红黄绿状态与趋势图。',
    '',
    '使用步骤：',
    '1. 「目标」页设指标目标值与方向（越高越好 / 越低越好）、责任人、数据来源。',
    '2. 「数据录入」页每周填一行（12 周容量，可续行）。',
    '3. 「看板」页自动显示：最新值、目标、状态、达成率，以及 PPM 与 Cpk 达标率趋势图。',
    '',
    '状态规则（自动）：',
    '· 越高越好：≥目标 → 达标（绿）；≥目标×90% → 预警（黄）；否则超标（红）',
    '· 越低越好：≤目标 → 达标（绿）；≤目标×110% → 预警（黄）；否则超标（红）',
    '',
    '说明：看板只做“呈现与判断”，数据来源仍是各工序的记录与 Minitab 分析结果。',
])

ws = wb.create_sheet('目标')
title(ws, 1, '指标目标与口径', 6)
header(ws, 2, ['指标', '目标值', '方向', '责任人', '数据来源', '备注'],
       [22, 12, 14, 14, 30, 24])
targets = [
    ('GR&R 通过率(%)', 85, '越高越好', '质量工程师', 'MSA 台账', 'GR&R<10% 的特性占比'),
    ('Cpk 达标率(%)', 95, '越高越好', '质量工程师', '能力报告汇总', 'Cpk≥1.33 的特性占比'),
    ('PPAP 一次通过率(%)', 90, '越高越好', '项目经理', 'PPAP 台账', '首次提交即通过'),
    ('客户端 PPM', 3000, '越低越好', '质量经理', '客户记分卡', '滚动 3 个月'),
    ('返工工时(h/周)', 200, '越低越好', '生产经理', '生产报表', ''),
    ('模板使用数(份)', 10, '越高越好', '质量经理', '模板台账', 'T01–T11 使用次数'),
    ('培训覆盖率(%)', 80, '越高越好', 'HR', '培训记录', '工程师+检验员'),
]
for i, row in enumerate(targets, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.fill = INPUTFILL
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(targets), 6)

ws = wb.create_sheet('数据录入')
title(ws, 1, '每周数据录入', 9)
header(ws, 2, ['周次', '日期', 'GR&R通过率%', 'Cpk达标率%', 'PPAP一次通过%', '客户端PPM', '返工工时', '模板使用数', '培训覆盖%'],
       [8, 12, 14, 13, 15, 12, 12, 12, 12])
for i in range(3, 63):
    ws.cell(row=i, column=1, value=i - 2).alignment = Alignment(horizontal='center')
    for c in range(2, 10):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 62, 9)
ws.freeze_panes = 'A3'
dv_num = DataValidation(type='decimal', operator='between', formula1='0', formula2='100000000', allow_blank=True)
ws.add_data_validation(dv_num); dv_num.add('C3:I62')

ws = wb.create_sheet('看板')
title(ws, 1, '质量看板 · 本周概览', 8)
ws.cell(row=2, column=1, value='（自动取「数据录入」中最新一行；无数据时显示“待录入”）').font = Font(size=9, color='808080')
ws.merge_cells('A2:H2')

# KPI 卡片：3 列 × 3 行
cards = [
    ('GR&R 通过率', 'C', 3), ('Cpk 达标率', 'D', 3), ('PPAP 一次通过', 'E', 3),
    ('客户端 PPM', 'F', 3), ('返工工时', 'G', 3), ('模板使用数', 'H', 3),
]
card_meta = [
    ('GR&R 通过率', 3, 'C'), ('Cpk 达标率', 4, 'D'), ('PPAP 一次通过', 5, 'E'),
    ('客户端 PPM', 6, 'F'), ('返工工时', 7, 'G'), ('模板使用数', 8, 'H'),
]
row0 = 4
for idx, (name, col_idx, _) in enumerate(card_meta):
    r = row0 + (idx // 3) * 5
    c = 1 + (idx % 3) * 3
    ws.cell(row=r, column=c, value=name).font = Font(bold=True, size=11, color=NAVY)
    ws.merge_cells(start_row=r, start_column=c, end_row=r, end_column=c + 1)
    ws.cell(row=r + 1, column=c, value=f'=IFERROR(LOOKUP(9E+307,数据录入!{get_column_letter(col_idx)}:{get_column_letter(col_idx)}),"待录入")')
    ws.cell(row=r + 1, column=c).font = Font(bold=True, size=20, color=NAVY)
    ws.merge_cells(start_row=r + 1, start_column=c, end_row=r + 1, end_column=c + 1)
    ws.cell(row=r + 2, column=c, value='目标')
    ws.cell(row=r + 2, column=c + 1, value=f'=目标!B{3+idx}').fill = CALCFILL
    ws.cell(row=r + 3, column=c, value='状态')
    # 状态公式：根据方向比较
    tgt_ref = f'目标!B{3+idx}'
    dir_ref = f'目标!C{3+idx}'
    latest_ref = f'{get_column_letter(c)}{r+1}'
    formula = (f'=IF({latest_ref}="待录入","待录入",'
               f'IF({dir_ref}="越高越好",'
               f'IF({latest_ref}>={tgt_ref},"达标",IF({latest_ref}>={tgt_ref}*0.9,"预警","超标")),'
               f'IF({latest_ref}<={tgt_ref},"达标",IF({latest_ref}<={tgt_ref}*1.1,"预警","超标"))))')
    ws.cell(row=r + 3, column=c + 1, value=formula).fill = CALCFILL
    ws.cell(row=r + 3, column=c + 1).alignment = Alignment(horizontal='center')

for rng in ['B7:C7', 'E7:F7', 'H7:I7', 'B12:C12', 'E12:F12', 'H12:I12']:
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'{rng.split(":")[0]}="达标"'], fill=PatternFill('solid', fgColor=GREEN)))
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'{rng.split(":")[0]}="预警"'], fill=PatternFill('solid', fgColor=ORANGE)))
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'{rng.split(":")[0]}="超标"'], fill=PatternFill('solid', fgColor=RED)))

# 趋势图数据区（引用数据录入）
chart1 = LineChart()
chart1.title = '客户端 PPM 趋势'
chart1.y_axis.title = 'PPM'
chart1.x_axis.title = '周次'
data = Reference(ws.parent['数据录入'], min_col=6, min_row=2, max_row=14)
cats = Reference(ws.parent['数据录入'], min_col=1, min_row=3, max_row=14)
chart1.add_data(data, titles_from_data=True)
chart1.set_categories(cats)
chart1.height = 8; chart1.width = 16
ws.add_chart(chart1, 'A16')

chart2 = LineChart()
chart2.title = 'Cpk 达标率与 GR&R 通过率'
chart2.y_axis.title = '%'
chart2.x_axis.title = '周次'
d1 = Reference(ws.parent['数据录入'], min_col=3, min_row=2, max_row=14)
d2 = Reference(ws.parent['数据录入'], min_col=4, min_row=2, max_row=14)
chart2.add_data(d1, titles_from_data=True)
chart2.add_data(d2, titles_from_data=True)
chart2.set_categories(cats)
chart2.height = 8; chart2.width = 16
ws.add_chart(chart2, 'I16')

# 状态汇总
ws.cell(row=32, column=1, value='红黄绿汇总').font = Font(bold=True, size=12, color=NAVY)
header(ws, 33, ['状态', '数量', '', '', '', '', '', ''], [12, 10, 10, 10, 10, 10, 10, 10])
for i, s in enumerate(['达标', '预警', '超标', '待录入'], start=34):
    ws.cell(row=i, column=1, value=s)
    ws.cell(row=i, column=2, value=f'=COUNTIF(B7:C7,"{s}")+COUNTIF(E7:F7,"{s}")+COUNTIF(H7:I7,"{s}")+COUNTIF(B12:C12,"{s}")+COUNTIF(E12:F12,"{s}")+COUNTIF(H12:I12,"{s}")')

wb.save(ROOT / 'T11-质量看板.xlsx')
print('T11 saved')

# =====================================================================
# 示例数据
# =====================================================================
wb = load_workbook(ROOT / 'T11-质量看板.xlsx')
ws = wb['数据录入']
rows = [
    (1, '2026-09-04', 62, 70, 50, 12500, 320, 2, 20),
    (2, '2026-09-11', 64, 72, 55, 11800, 310, 3, 25),
    (3, '2026-09-18', 68, 75, 60, 10200, 300, 4, 30),
    (4, '2026-09-25', 71, 78, 65, 8600, 280, 5, 35),
    (5, '2026-10-02', 74, 80, 70, 7200, 270, 6, 42),
    (6, '2026-10-09', 76, 82, 72, 6100, 260, 7, 48),
    (7, '2026-10-16', 79, 85, 75, 5400, 250, 8, 55),
    (8, '2026-10-23', 81, 87, 78, 4600, 240, 9, 60),
    (9, '2026-10-30', 83, 89, 82, 3800, 230, 10, 66),
    (10, '2026-11-06', 84, 91, 85, 3200, 220, 11, 70),
    (11, '2026-11-13', 85, 93, 88, 2900, 210, 12, 74),
    (12, '2026-11-20', 86, 95, 90, 2600, 200, 13, 78),
]
for i, row in enumerate(rows, start=3):
    for j, v in enumerate(row, start=1):
        ws.cell(row=i, column=j, value=v)
wb.save(ROOT / 'T11-质量看板-示例.xlsx')
print('T11 example saved')
print('files:', sorted(p.name for p in ROOT.glob('*.xlsx')))


