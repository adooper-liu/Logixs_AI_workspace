# 生成 T07 CSR 矩阵 + T10 培训与资格 + T12 项目复盘（含示例）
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
# T07 客户 CSR 矩阵
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes(ws, 'T07 客户 CSR 矩阵 · 使用说明', [
    '',
    '用途：六个客户各占 15–20%，要求不同。数据与分析只做一套，对外按客户裁剪——这张表就是“裁剪依据”。',
    '',
    '使用步骤：',
    '1. 「CSR 矩阵」按维度 × 客户填写；不确定的标“待核实”，并在「待核实清单」登记。',
    '2. 填「内部统一口径」列：取所有客户中最严的要求作为内部分析标准。',
    '3. 「证据包」列出六客户通用底稿，标状态与存放位置。',
    '4. 新项目立项时，先查本表该客户一列，标出加严项。',
    '',
    '重要：本表是通用框架，具体门槛与提交物必须以客户最新 CSR 文件与 SQE 确认为准，不得直接引用。',
])

ws = wb.create_sheet('CSR 矩阵')
title(ws, 1, '六客户 CSR 对照矩阵', 9)
header(ws, 2, ['维度', '大众（欧系）', '通用（美系）', '福特（美系）', '日系', '自主', '新能源', '内部统一口径（取最严）', '备注/核实点'],
       [22, 18, 18, 18, 18, 18, 18, 22, 26])

rows = [
    ('初始能力 Ppk', '≥1.67', '≥1.67', '≥1.67', '≥1.33–1.67', '≥1.33–1.67', '≥1.67', '', '以 CSR 文件为准'),
    ('量产 Cpk', '≥1.33', '≥1.33', '≥1.33', '≥1.33', '≥1.33', '≥1.33–1.67', '', '特殊特性加严'),
    ('特殊特性门槛', '按 CC/SC', '按 CC/SC', '按 CC/SC', '按 CC/SC', '按 CC/SC', '按 CC/SC', '', ''),
    ('PPAP 提交等级', '等级 3', '等级 3', '等级 3', '等级 3', '等级 3', '等级 3', '', '个别客户要附加材料'),
    ('MSA 要求', 'GR&R<10%', 'GR&R<10%', 'GR&R<10%', 'GR&R<10%', 'GR&R<10%', 'GR&R<10%', '', '属性特性要 Kappa'),
    ('SPC 要求', '控制计划+能力', '控制计划+能力', '控制计划+能力', '控制图运行', '控制计划', '数据实时上传', '', ''),
    ('审核形式', '过程审核', '体系/过程审核', '体系/过程审核', '现场改善审核', '体系审核', '项目节点评审', '', '提前准备证据包'),
    ('4M 变更通知', '提前书面', '提前书面', '提前书面', '事前确认', '事前通知', '快速通知', '', '期限按合同'),
    ('文件语言', '英文/中文', '英文', '英文', '日文/中文', '中文', '中文/英文', '', '翻译成本计入'),
    ('典型关注点', '过程能力与追溯', '防错与响应', '防错与响应', '现场管理与改善', '交付与成本', '迭代速度与数据', '', ''),
    ('CSR 文件编号', '', '', '', '', '', '', '', ''),
    ('CSR 版本/日期', '', '', '', '', '', '', '', ''),
    ('SQE 联系人', '', '', '', '', '', '', '', ''),
]
for i, row in enumerate(rows, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        if j >= 2:
            c.fill = INPUTFILL
        c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center' if j > 1 else 'left')
box(ws, 2, 1, 2 + len(rows), 9)
ws.freeze_panes = 'B3'

ws = wb.create_sheet('证据包')
title(ws, 1, '六客户通用证据包（底稿）', 6)
header(ws, 2, ['#', '证据', '内容要求', '状态', '存放位置', '责任人'], [5, 24, 40, 12, 30, 12])
ev = [
    ('控制计划', '含特殊特性、反应计划、抽样频次', '已完成', r'\\fileserver\PPAP\KN2201\07_控制计划', '工艺'),
    ('MSA 报告', 'GR&R + 偏倚/线性，GR&R<10%', '进行中', r'\\fileserver\PPAP\KN2201\08_MSA', '质量'),
    ('能力研究', '25 子组×5 或 300 件连续，Cp/Cpk/Pp/Ppk', '已完成', r'\\fileserver\PPAP\KN2201\11_能力', '质量'),
    ('控制图与处置', '判异记录、反应计划执行', '进行中', r'\\fileserver\PPAP\KN2201\07_控制计划', '检验'),
    ('追溯记录', '件号/时间/机台/材料批', '已完成', r'\\fileserver\PPAP\KN2201\09_追溯', '生产'),
    ('变更记录', '4M 变更评估与客户通知', '未开始', r'\\fileserver\PPAP\KN2201\02_变更', '工艺'),
]
for i, row in enumerate(ev, start=3):
    ws.cell(row=i, column=1, value=i - 2).alignment = Alignment(horizontal='center')
    for j, v in enumerate(row, start=2):
        c = ws.cell(row=i, column=j, value=v)
        c.fill = INPUTFILL
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(ev), 6)
dv_st = DataValidation(type='list', formula1='"未开始,进行中,已完成"', allow_blank=True)
ws.add_data_validation(dv_st); dv_st.add(f'D3:D{2+len(ev)}')
ws.conditional_formatting.add(f'D3:D{2+len(ev)}', CellIsRule(operator='equal', formula=['"已完成"'], fill=PatternFill('solid', fgColor=GREEN)))

ws = wb.create_sheet('待核实清单')
title(ws, 1, '待核实清单（启动 1 周内完成）', 5)
header(ws, 2, ['#', '需核实事项', '找谁核实', '期限', '状态'], [5, 50, 16, 12, 12])
todo = [
    '六个客户最新版 CSR 文件编号与日期',
    '各客户能力门槛（初始/量产/特殊特性）',
    '各客户 PPAP 提交等级与附加材料',
    '各客户变更通知期限与模板',
    '各客户审核形式与最近一次问题点',
    '各客户 SQE 联系人与沟通渠道',
]
for i, t in enumerate(todo, start=3):
    ws.cell(row=i, column=1, value=i - 2).alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=2, value=t)
    for c in [3, 4, 5]:
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 2 + len(todo), 5)
dv_t = DataValidation(type='list', formula1='"未开始,进行中,已完成"', allow_blank=True)
ws.add_data_validation(dv_t); dv_t.add(f'E3:E{2+len(todo)}')

wb.save(ROOT / 'T07-客户CSR矩阵.xlsx')
print('T07 saved')


# =====================================================================
# T10 培训与资格记录
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes(ws, 'T10 培训与资格记录 · 使用说明', [
    '',
    '用途：记录课程开展、学员成绩、资格授权与到期复训，回答“谁能签能力报告”。',
    '',
    '使用步骤：',
    '1. 「课程台账」记录每次开课：模块、课时、讲师、日期、参训与通过人数，通过率自动算。',
    '2. 「学员成绩」录入每人各模块分数，自动算平均与是否通过（≥80）。',
    '3. 「资格授权」按角色配置必修模块与授权范围，记录授权日期。',
    '4. 「复训提醒」自动算到期日（授权+2 年）与状态（有效/即将到期/已过期）。',
    '',
    '规则：',
    '· 工程师授权需 M1–M4 + M6 通过，并提交 1 份真实数据报告。',
    '· 未授权者不得单独签署 PPAP 能力报告。',
    '· 资格有效期 2 年，到期需复训或提交 1 份分析报告续期。',
])

ws = wb.create_sheet('课程台账')
title(ws, 1, '课程开展台账', 9)
header(ws, 2, ['模块', '主题', '课时', '讲师', '开课日期', '参训人数', '通过人数', '通过率', '备注'],
       [8, 22, 8, 12, 14, 10, 10, 10, 24])
courses = [('M1', '数据与测量系统', 4), ('M2', '过程稳定性', 4), ('M3', '过程能力', 4),
           ('M4', '根因分析', 6), ('M5', '实验设计 DOE', 8), ('M6', 'PPAP 与客户沟通', 4)]
for i, (m, t, h) in enumerate(courses, start=3):
    ws.cell(row=i, column=1, value=m).alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=2, value=t)
    ws.cell(row=i, column=3, value=h).alignment = Alignment(horizontal='center')
    for c in [4, 5, 6, 7, 9]:
        ws.cell(row=i, column=c).fill = INPUTFILL
    ws.cell(row=i, column=8, value=f'=IF(OR(F{i}="",G{i}=""),"",G{i}/F{i})').fill = CALCFILL
    ws.cell(row=i, column=8).number_format = '0%'
box(ws, 2, 1, 2 + len(courses), 9)

ws = wb.create_sheet('学员成绩')
title(ws, 1, '学员成绩与通过判定', 12)
header(ws, 2, ['姓名', '部门', '角色', 'M1', 'M2', 'M3', 'M4', 'M5', 'M6', '平均分', '是否通过', '授权状态'],
       [10, 12, 14, 7, 7, 7, 7, 7, 7, 9, 10, 12])
for i in range(3, 23):
    for c in [1, 2, 3] + list(range(4, 10)) + [12]:
        ws.cell(row=i, column=c).fill = INPUTFILL
    ws.cell(row=i, column=10, value=f'=IF(COUNT(D{i}:I{i})=0,"",ROUND(AVERAGE(D{i}:I{i}),1))').fill = CALCFILL
    ws.cell(row=i, column=11, value=f'=IF(J{i}="","",IF(J{i}>=80,"通过","未通过"))').fill = CALCFILL
box(ws, 2, 1, 22, 12)
dv_role = DataValidation(type='list', formula1='"检验员,质量工程师,工艺工程师,项目/黑带,管理层"', allow_blank=True)
dv_auth = DataValidation(type='list', formula1='"未授权,可判读,可签报告,可主导项目"', allow_blank=True)
ws.add_data_validation(dv_role); dv_role.add('C3:C22')
ws.add_data_validation(dv_auth); dv_auth.add('L3:L22')
ws.conditional_formatting.add('K3:K22', CellIsRule(operator='equal', formula=['"通过"'], fill=PatternFill('solid', fgColor=GREEN)))
ws.conditional_formatting.add('K3:K22', CellIsRule(operator='equal', formula=['"未通过"'], fill=PatternFill('solid', fgColor=RED)))
ws.freeze_panes = 'A3'

ws = wb.create_sheet('资格授权')
title(ws, 1, '角色与授权要求', 5)
header(ws, 2, ['角色', '必修模块', '授权范围', '考核要求', '签字权限'], [14, 22, 30, 30, 16])
auth = [
    ('检验员', 'M1 精简 + M2', '控制图判读与异常上报', '判异题 80%', '无'),
    ('质量工程师', 'M0–M4、M6', 'MSA/能力/报告', '课后测≥80 + 真实报告', '可签能力报告'),
    ('工艺工程师', 'M1–M3、M4', '参数与夹具改善、反应计划', '课后测≥80', '无'),
    ('项目/黑带', 'M0–M6', 'DOE、改善项目主导', 'DOE 案例 + 收益核算', '可签项目报告'),
    ('管理层', '概览', '看板与决策', '无', '批准'),
]
for i, row in enumerate(auth, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(auth), 5)

ws = wb.create_sheet('复训提醒')
title(ws, 1, '资格有效期与复训提醒（授权 +2 年）', 7)
header(ws, 2, ['姓名', '资格类型', '授权日期', '到期日', '剩余天数', '状态', '备注'], [10, 18, 14, 14, 10, 12, 22])
for i in range(3, 23):
    for c in [1, 2, 3, 7]:
        ws.cell(row=i, column=c).fill = INPUTFILL
    ws.cell(row=i, column=4, value=f'=IF(C{i}="","",C{i}+730)').fill = CALCFILL
    ws.cell(row=i, column=4).number_format = 'yyyy-mm-dd'
    ws.cell(row=i, column=5, value=f'=IF(D{i}="","",D{i}-TODAY())').fill = CALCFILL
    ws.cell(row=i, column=6, value=f'=IF(D{i}="","",IF(TODAY()>D{i},"已过期",IF(D{i}-TODAY()<=60,"即将到期","有效")))').fill = CALCFILL
box(ws, 2, 1, 22, 7)
ws.conditional_formatting.add('F3:F22', CellIsRule(operator='equal', formula=['"已过期"'], fill=PatternFill('solid', fgColor=RED)))
ws.conditional_formatting.add('F3:F22', CellIsRule(operator='equal', formula=['"即将到期"'], fill=PatternFill('solid', fgColor=ORANGE)))
ws.conditional_formatting.add('F3:F22', CellIsRule(operator='equal', formula=['"有效"'], fill=PatternFill('solid', fgColor=GREEN)))

wb.save(ROOT / 'T10-培训与资格记录.xlsx')
print('T10 saved')


# =====================================================================
# T12 项目复盘
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes(ws, 'T12 项目复盘 · 使用说明', [
    '',
    '用途：项目结束（12 周）或阶段性（第 6 周）复盘，回答三件事：目标达成了吗、为什么、下一步做什么。',
    '',
    '使用步骤：',
    '1. 「复盘概览」填指标基线、目标、实际与方向，自动算达成率与判定。',
    '2. 「经验教训」逐条记录：做得好/待改进、类别、影响、应对、责任人。',
    '3. 「下一步计划」列出行动、责任人、期限、状态。',
    '4. 「复制情况」记录模板复用与推广进度。',
    '',
    '原则：复盘不是追责，是找可复制的做法与可避免的坑。每条经验都要落到“下次怎么做”。',
])

ws = wb.create_sheet('复盘概览')
title(ws, 1, '项目复盘概览', 7)
ws.cell(row=2, column=1, value='项目名称').font = Font(bold=True)
ws.cell(row=2, column=2, value='').fill = INPUTFILL
ws.cell(row=2, column=3, value='周期').font = Font(bold=True)
ws.cell(row=2, column=4, value='').fill = INPUTFILL
ws.cell(row=2, column=5, value='复盘日期').font = Font(bold=True)
ws.cell(row=2, column=6, value='').fill = INPUTFILL

header(ws, 4, ['指标', '基线', '目标', '实际', '方向', '达成率', '判定'],
       [20, 12, 12, 12, 14, 12, 12])
data = [
    ('孔径 Cpk', 1.04, 1.33, 1.41, '越高越好'),
    ('同轴度 Ppk', 0.90, 1.33, 1.35, '越高越好'),
    ('GR&R（%）', 33.6, 10, 8.9, '越低越好'),
    ('客户端 PPM', 12500, 6000, 4800, '越低越好'),
    ('PPAP 一次通过率（%）', 50, 90, 100, '越高越好'),
    ('培训通过人数', 0, 6, 6, '越高越好'),
]
for i, row in enumerate(data, start=5):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.fill = INPUTFILL if j <= 5 else CALCFILL
        c.alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=6, value=f'=IF(OR(C{i}="",D{i}=""),"",IF(E{i}="越高越好",D{i}/C{i},C{i}/D{i}))').fill = CALCFILL
    ws.cell(row=i, column=6).number_format = '0%'
    ws.cell(row=i, column=7, value=f'=IF(F{i}="","",IF(F{i}>=1,"达成","未达成"))').fill = CALCFILL
box(ws, 4, 1, 4 + len(data), 7)
ws.conditional_formatting.add(f'G5:G{4+len(data)}', CellIsRule(operator='equal', formula=['"达成"'], fill=PatternFill('solid', fgColor=GREEN)))
ws.conditional_formatting.add(f'G5:G{4+len(data)}', CellIsRule(operator='equal', formula=['"未达成"'], fill=PatternFill('solid', fgColor=RED)))

ws = wb.create_sheet('经验教训')
title(ws, 1, '经验教训（做得好 / 待改进）', 6)
header(ws, 2, ['类别', '条目', '影响', '下次怎么做', '责任人', '状态'], [12, 40, 26, 40, 10, 10])
for i in range(3, 18):
    for c in range(1, 7):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 17, 6)
dv_cat = DataValidation(type='list', formula1='"做得好,待改进"', allow_blank=True)
ws.add_data_validation(dv_cat); dv_cat.add('A3:A17')

ws = wb.create_sheet('下一步计划')
title(ws, 1, '下一步行动', 6)
header(ws, 2, ['#', '行动', '责任人', '期限', '状态', '备注'], [5, 46, 12, 12, 12, 24])
for i in range(3, 18):
    ws.cell(row=i, column=1, value=i - 2).alignment = Alignment(horizontal='center')
    for c in range(2, 7):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 17, 6)
dv_act = DataValidation(type='list', formula1='"未开始,进行中,已完成"', allow_blank=True)
ws.add_data_validation(dv_act); dv_act.add('E3:E17')

ws = wb.create_sheet('复制情况')
title(ws, 1, '模板复制与推广进度', 6)
header(ws, 2, ['复制件/客户', '使用模板', '开始日期', '完成日期', '重复问题数', '结论'], [22, 26, 14, 14, 12, 26])
for i in range(3, 13):
    for c in range(1, 7):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 12, 6)

wb.save(ROOT / 'T12-项目复盘.xlsx')
print('T12 saved')

# =====================================================================
# 示例
# =====================================================================
# T07 示例：填内部口径与联系人占位
wb = load_workbook(ROOT / 'T07-客户CSR矩阵.xlsx')
ws = wb['CSR 矩阵']
ws['H3'] = '≥1.67'
ws['H4'] = '≥1.33'
ws['H5'] = '≥1.67'
ws['H8'] = '提前书面'
ws['H9'] = '英文+中文'
for col in range(2, 8):
    ws.cell(row=13, column=col, value='待核实')
    ws.cell(row=14, column=col, value='待核实')
    ws.cell(row=15, column=col, value='待核实')
wb.save(ROOT / 'T07-客户CSR矩阵-示例.xlsx')

# T10 示例：6 名学员
wb = load_workbook(ROOT / 'T10-培训与资格记录.xlsx')
ws = wb['课程台账']
for i, (date, n, p) in enumerate([('2026-09-05', 8, 7), ('2026-09-12', 8, 7), ('2026-09-19', 7, 6),
                                  ('2026-09-26', 6, 5), ('2026-10-10', 5, 4), ('2026-10-17', 6, 6)], start=3):
    ws.cell(row=i, column=4, value='张工' if i % 2 else '李工')
    ws.cell(row=i, column=5, value=date)
    ws.cell(row=i, column=6, value=n)
    ws.cell(row=i, column=7, value=p)

ws = wb['学员成绩']
students = [
    ('张伟', '质量部', '质量工程师', 88, 85, 90, 82, 76, 86),
    ('李娜', '质量部', '质量工程师', 92, 90, 88, 85, 80, 90),
    ('王强', '工艺部', '工艺工程师', 85, 88, 86, 80, 72, 78),
    ('赵敏', '质量部', '检验员', 90, 86, None, None, None, None),
    ('陈刚', '生产部', '检验员', 82, 80, None, None, None, None),
    ('刘洋', '项目部', '项目/黑带', 95, 92, 90, 88, 85, 92),
]
for i, row in enumerate(students, start=3):
    for j, v in enumerate(row, start=1):
        ws.cell(row=i, column=j, value=v)
    ws.cell(row=i, column=12, value='可签报告' if row[2] in ('质量工程师', '项目/黑带') else '可判读')

ws = wb['复训提醒']
for i, (name, typ, date) in enumerate([('张伟', '能力报告签署', '2024-12-01'),
                                       ('李娜', '能力报告签署', '2024-11-15'),
                                       ('刘洋', '项目主导', '2025-06-01'),
                                       ('赵敏', '控制图判读', '2025-09-01')], start=3):
    ws.cell(row=i, column=1, value=name)
    ws.cell(row=i, column=2, value=typ)
    ws.cell(row=i, column=3, value=date)
wb.save(ROOT / 'T10-培训与资格记录-示例.xlsx')

# T12 示例
wb = load_workbook(ROOT / 'T12-项目复盘.xlsx')
ws = wb['复盘概览']
ws['B2'] = 'Minitab 能力建设与试点（KN-2201）'
ws['D2'] = '2026-09 ~ 2026-12'
ws['F2'] = '2026-12-20'
ws = wb['经验教训']
lessons = [
    ('做得好', '试点即作业，学员用真实数据练习，学完就能用', '培训转化率高', '后续每个项目延续此模式', '项目经理', '已完成'),
    ('做得好', '先 MSA 后能力，避免了用不可信数据做判断', '根因定位准确', '写入管理办法', '质量经理', '已完成'),
    ('待改进', 'GR&R 整改比预期多花 2 周（夹具改造）', '进度延后', '下次预留缓冲并提前评估夹具', '工艺', '进行中'),
    ('待改进', '客户 CSR 收集不全，PPAP 返工一次', '一次通过率受影响', '立项第 1 周完成 CSR 矩阵', '质量经理', '进行中'),
]
for i, row in enumerate(lessons, start=3):
    for j, v in enumerate(row, start=1):
        ws.cell(row=i, column=j, value=v)
ws = wb['下一步计划']
plans = [
    (1, '复制到 KN-2305（同平台）', '张伟', '2027-01-31', '未开始', ''),
    (2, '补齐六客户 CSR 矩阵并核实门槛', '李娜', '2027-01-15', '进行中', ''),
    (3, 'T07–T12 模板全面上线', '项目经理', '2027-02-28', '进行中', ''),
]
for i, row in enumerate(plans, start=3):
    for j, v in enumerate(row, start=1):
        ws.cell(row=i, column=j, value=v)
wb.save(ROOT / 'T12-项目复盘-示例.xlsx')

print('examples saved')
print('total xlsx:', len(list(ROOT.glob('*.xlsx'))))

