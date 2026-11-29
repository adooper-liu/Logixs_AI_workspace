# 生成 T13 特殊特性清单 / T14 DFMEA-PFMEA / T16 过程流程图（含示例）
import subprocess, sys
try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.utils import get_column_letter
except ImportError:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'openpyxl'])
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.utils import get_column_letter

from pathlib import Path

ROOT = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板')
ROOT.mkdir(parents=True, exist_ok=True)

NAVY = '1F4E79'
YELLOW = 'FFF2CC'; GREY = 'F2F2F2'; GREEN = 'C6EFCE'; RED = 'FFC7CE'; ORANGE = 'FFEB9C'
thin = Side(style='thin', color='BFBFBF')
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HFONT = Font(color='FFFFFF', bold=True, size=9)
HFILL = PatternFill('solid', fgColor=NAVY)
INPUTFILL = PatternFill('solid', fgColor=YELLOW)
CALCFILL = PatternFill('solid', fgColor=GREY)


def title(ws, row, text, ncols=8):
    ws.cell(row=row, column=1, value=text).font = Font(bold=True, size=14, color=NAVY)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    ws.row_dimensions[row].height = 24


def header(ws, row, cols, widths=None, height=36):
    for i, c in enumerate(cols, start=1):
        cell = ws.cell(row=row, column=i, value=c)
        cell.fill = HFILL; cell.font = HFONT
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[row].height = height
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w


def box(ws, r1, c1, r2, c2):
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            ws.cell(row=r, column=c).border = BORDER


def notes(ws, ttl, lines, width=112):
    title(ws, 1, ttl, 6)
    for i, t in enumerate(lines, start=2):
        ws.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True, vertical='top')
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=6)
        ws.row_dimensions[i].height = 28 if t else 8
    ws.column_dimensions['A'].width = width


# =====================================================================
# T13 特殊特性清单
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes(ws, 'T13 特殊特性清单 · 使用说明', [
    '',
    '用途：把客户要求、图纸、法规、FMEA 里的“特殊特性”集中管理，并追踪它传到哪（FMEA / 控制计划 / 作业指导书）。',
    '',
    '什么是特殊特性：',
    '· CC（关键特性）：影响安全或法规符合性，失效可能造成人身伤害；',
    '· SC（重要特性）：影响客户装配、性能、耐久或引起重大抱怨；',
    '· —：一般特性。',
    '',
    '填写顺序：',
    '1. 从客户 CSR、图纸、法规、DFMEA 严重度≥9 的项，逐条录入；',
    '2. 标注分类与来源（依据哪份文件哪一条）；',
    '3. 填“传递至”：FMEA 编号 / 控制计划行号，确保每个特殊特性都能追到控制措施；',
    '4. 汇总页自动统计 CC/SC 数量与“未传递”数量。',
    '',
    '原则：特殊特性不是越多越好。CC 泛滥等于没有重点，审核时反而被质疑。',
])

ws = wb.create_sheet('特殊特性清单')
title(ws, 1, '特殊特性清单（CC / SC）', 12)
header(ws, 2, ['序号', '特性编号', '零件/工序', '特性描述', '类型', '规格/公差',
               '分类', '来源', '依据（文件/条款）', '传递至（FMEA/CP）', '责任人', '备注'],
       [5, 10, 16, 24, 10, 16, 8, 12, 22, 20, 9, 18])

rows = 40
for i in range(3, 3 + rows):
    ws.cell(row=i, column=1, value=i - 2).alignment = Alignment(horizontal='center')
    for c in range(2, 13):
        ws.cell(row=i, column=c).fill = INPUTFILL
    ws.cell(row=i, column=4).alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + rows, 12)

dv_type = DataValidation(type='list', formula1='"尺寸,材料,性能,外观,功能,安全"', allow_blank=True)
dv_cls = DataValidation(type='list', formula1='"CC,SC,—"', allow_blank=True)
dv_src = DataValidation(type='list', formula1='"客户要求,图纸,法规,DFMEA,PFMEA,历史问题"', allow_blank=True)
ws.add_data_validation(dv_type); dv_type.add(f'E3:E{2+rows}')
ws.add_data_validation(dv_cls); dv_cls.add(f'G3:G{2+rows}')
ws.add_data_validation(dv_src); dv_src.add(f'H3:H{2+rows}')
ws.conditional_formatting.add(f'G3:G{2+rows}', CellIsRule(operator='equal', formula=['"CC"'], fill=PatternFill('solid', fgColor=RED)))
ws.conditional_formatting.add(f'G3:G{2+rows}', CellIsRule(operator='equal', formula=['"SC"'], fill=PatternFill('solid', fgColor=ORANGE)))
ws.freeze_panes = 'C3'

ws = wb.create_sheet('汇总')
title(ws, 1, '自动汇总', 4)
header(ws, 2, ['统计项', '数量', '说明', ''], [24, 10, 50, 4])
stats = [
    ('CC 数量', '=COUNTIF(特殊特性清单!G3:G42,"CC")', '安全/法规相关'),
    ('SC 数量', '=COUNTIF(特殊特性清单!G3:G42,"SC")', '重要特性'),
    ('特殊特性合计', '=B3+B4', ''),
    ('未填传递至的数量', '=SUMPRODUCT((特殊特性清单!G3:G42<>"")*(特殊特性清单!G3:G42<>"—")*(特殊特性清单!J3:J42=""))', '特殊特性必须能追到 FMEA/控制计划'),
    ('结论', '=IF(B6=0,"全部已传递","存在未传递的特殊特性")', ''),
]
for i, (name, formula, note) in enumerate(stats, start=3):
    ws.cell(row=i, column=1, value=name).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=formula); c.fill = CALCFILL
    c.alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=3, value=note)
box(ws, 2, 1, 2 + len(stats), 3)

ws = wb.create_sheet('分类判定指引')
title(ws, 1, 'CC / SC 判定指引', 4)
header(ws, 2, ['分类', '判定标准', '典型例子', '传递要求'], [8, 44, 34, 34])
guide = [
    ('CC', '失效可能导致人身伤害、违反法规或客户安全要求', '制动件强度、安全气囊尺寸、安全带固定点', 'DFMEA 必须分析；控制计划必须 SPC/100% 检；Ppk≥1.67'),
    ('SC', '失效影响客户装配、性能、耐久或引起重大抱怨', '装配孔位置度、密封面平面度、扭矩', 'PFMEA 分析；控制计划有控制方法与频次；Cpk≥1.33'),
    ('—', '一般特性，失效影响轻微', '外观非关键区域、非配合尺寸', '常规检验即可'),
]
for i, row in enumerate(guide, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(guide), 4)

wb.save(ROOT / 'T13-特殊特性清单.xlsx')
print('T13 saved')

# =====================================================================
# T14 DFMEA / PFMEA
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes(ws, 'T14 DFMEA / PFMEA · 使用说明', [
    '',
    '用途：记录设计与过程的失效模式、原因、现行控制与改进措施。DFMEA 管设计，PFMEA 管过程。',
    '',
    'AIAG-VDA 七步法（简版）：',
    '1 策划与准备 → 2 结构分析 → 3 功能分析 → 4 失效分析 → 5 风险分析 → 6 优化 → 7 结果文件化。',
    '本表覆盖第 3–6 步的落地字段。',
    '',
    '关键列：',
    '· S 严重度：失效后果的严重程度（1–10，10 最严重）；',
    '· O 频度：原因发生的可能性（1–10）；',
    '· D 探测度：现行控制能发现的程度（1–10，10 最难发现）；',
    '· RPN = S×O×D（传统法）；AIAG-VDA 用 AP（行动优先级 H/M/L），见「AP 矩阵」页；',
    '· 建议措施必须落到责任人、期限，并记录措施后的 S/O/D。',
    '',
    '原则：FMEA 不是填表，是“先想清楚会怎么坏，再决定控什么”。它的输出直接喂给控制计划（T15）。',
])

def fmea_sheet(name, ttl, first_col):
    ws = wb.create_sheet(name)
    title(ws, 1, ttl, 20)
    head = [
        ('项目/零件', '', 'FMEA 编号', '', '版本/日期', '', '小组', ''),
    ]
    ws.cell(row=3, column=1, value='项目/零件').font = Font(bold=True, size=9)
    ws.cell(row=3, column=2, value='').fill = INPUTFILL
    ws.merge_cells('B3:D3')
    ws.cell(row=3, column=5, value='FMEA 编号').font = Font(bold=True, size=9)
    ws.cell(row=3, column=6, value='').fill = INPUTFILL
    ws.merge_cells('F3:H3')
    ws.cell(row=3, column=9, value='版本/日期').font = Font(bold=True, size=9)
    ws.cell(row=3, column=10, value='').fill = INPUTFILL
    ws.merge_cells('J3:L3')
    ws.cell(row=3, column=13, value='小组').font = Font(bold=True, size=9)
    ws.cell(row=3, column=14, value='').fill = INPUTFILL
    ws.merge_cells('N3:R3')

    cols = ['序号', first_col, '功能/要求', '失效模式', '失效后果', 'S', '失效原因', 'O',
            '现行预防控制', '现行探测控制', 'D', 'RPN', 'AP', '建议措施', '责任人', '期限',
            '措施后 S', '措施后 O', '措施后 D', '措施后 AP']
    widths = [4, 16, 18, 18, 20, 5, 20, 5, 20, 20, 5, 7, 6, 24, 9, 10, 7, 7, 7, 8]
    header(ws, 5, cols, widths, height=40)
    rows = 25
    for i in range(6, 6 + rows):
        ws.cell(row=i, column=1, value=i - 5).alignment = Alignment(horizontal='center')
        for c in range(2, 21):
            ws.cell(row=i, column=c).fill = INPUTFILL
        ws.cell(row=i, column=12, value=f'=IF(COUNT(F{i},H{i},K{i})=3,F{i}*H{i}*K{i},"")').fill = CALCFILL
        for c in (2, 3, 4, 5, 7, 9, 10, 14):
            ws.cell(row=i, column=c).alignment = Alignment(wrap_text=True, vertical='top')
    box(ws, 5, 1, 5 + rows, 20)
    dv_ap = DataValidation(type='list', formula1='"H,M,L"', allow_blank=True)
    ws.add_data_validation(dv_ap); dv_ap.add(f'M6:M{5+rows}'); dv_ap.add(f'T6:T{5+rows}')
    ws.freeze_panes = 'C6'
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.paperSize = 8
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    return ws

fmea_sheet('DFMEA', 'DFMEA（设计失效模式与影响分析）', '设计要素')
fmea_sheet('PFMEA', 'PFMEA（过程失效模式与影响分析）', '工序/过程步骤')

ws = wb.create_sheet('评分准则')
title(ws, 1, 'S / O / D 评分准则（简版，完整版见 AIAG-VDA 手册）', 4)
header(ws, 2, ['维度', '分值', '判定', '示例'], [8, 8, 44, 34])
criteria = [
    ('S', '9–10', '影响安全/法规，无预警', '制动失效、安全件断裂'),
    ('S', '7–8', '主要功能丧失，客户无法装配', '孔径超差导致装不进'),
    ('S', '4–6', '次要功能下降或客户抱怨', '异响、外观缺陷'),
    ('S', '1–3', '几乎无影响', '非配合面轻微划痕'),
    ('O', '8–10', '原因几乎必然发生', '手工操作无防错'),
    ('O', '4–7', '原因可能发生', '刀具磨损未监控'),
    ('O', '1–3', '原因很少发生', '有防错装置且验证有效'),
    ('D', '8–10', '现行控制难以发现', '仅靠目视、无记录'),
    ('D', '4–7', '可能发现', '抽检、巡检'),
    ('D', '1–3', '几乎必然发现', '100% 自动检测、防错'),
]
for i, row in enumerate(criteria, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(criteria), 4)

ws = wb.create_sheet('AP 矩阵')
title(ws, 1, 'AP 行动优先级矩阵（AIAG-VDA 简化示意，以手册为准）', 7)
header(ws, 2, ['S \\ O', 'O 8–10', 'O 6–7', 'O 4–5', 'O 2–3', 'O 1', '说明'], [8, 12, 12, 12, 12, 12, 30])
matrix = [
    ('S 9–10', 'H', 'H', 'H', 'H', 'M', '安全相关，优先处理'),
    ('S 7–8', 'H', 'H', 'H', 'M', 'L', ''),
    ('S 4–6', 'H', 'M', 'M', 'L', 'L', ''),
    ('S 2–3', 'M', 'L', 'L', 'L', 'L', ''),
    ('S 1', 'L', 'L', 'L', 'L', 'L', ''),
]
for i, row in enumerate(matrix, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.alignment = Alignment(horizontal='center', vertical='center')
box(ws, 2, 1, 2 + len(matrix), 6)

wb.save(ROOT / 'T14-FMEA.xlsx')
print('T14 saved')

# =====================================================================
# T16 过程流程图
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes(ws, 'T16 过程流程图 · 使用说明', [
    '',
    '用途：把生产过程画成“工序链”，标出每道工序的输入输出、设备、特殊特性与控制方法，作为 PFMEA 与控制计划的骨架。',
    '',
    '填写顺序：',
    '1. 「过程流程图」页按实际顺序逐工序填：加工、检验、搬运、存储、返工都要列；',
    '2. 每道工序标出输入（材料/半成品）与输出（半成品/成品）；',
    '3. 标出特殊特性（CC/SC）落在哪几道工序；',
    '4. 填“下一步”序号，形成工序链；返工要单独标出一条回路；',
    '5. 「汇总」页自动统计工序数、特殊特性工序数、检验点数量。',
    '',
    '三个常见错误：',
    '· 漏掉清洗、去毛刺、终检等辅助工序（往往是问题来源）；',
    '· 返工回路没画，返工品混入正常批；',
    '· 特殊特性没标，导致 PFMEA 与控制计划漏项。',
])

ws = wb.create_sheet('过程流程图')
title(ws, 1, '过程流程图（工序清单式）', 12)
header(ws, 2, ['序号', '工序号', '工序名称', '类型', '输入', '输出', '设备/工装',
               '特殊特性', '控制方法', '记录', '责任人', '下一步'],
       [5, 8, 20, 10, 18, 18, 16, 10, 14, 14, 9, 8])
rows = 30
for i in range(3, 3 + rows):
    ws.cell(row=i, column=1, value=i - 2).alignment = Alignment(horizontal='center')
    for c in range(2, 13):
        ws.cell(row=i, column=c).fill = INPUTFILL
    ws.cell(row=i, column=3).alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + rows, 12)

dv_kind = DataValidation(type='list', formula1='"加工,检验,搬运,存储,返工"', allow_blank=True)
dv_cc = DataValidation(type='list', formula1='"CC,SC,—"', allow_blank=True)
ws.add_data_validation(dv_kind); dv_kind.add(f'D3:D{2+rows}')
ws.add_data_validation(dv_cc); dv_cc.add(f'H3:H{2+rows}')
ws.conditional_formatting.add(f'D3:D{2+rows}', CellIsRule(operator='equal', formula=['"返工"'], fill=PatternFill('solid', fgColor=ORANGE)))
ws.conditional_formatting.add(f'H3:H{2+rows}', CellIsRule(operator='equal', formula=['"CC"'], fill=PatternFill('solid', fgColor=RED)))
ws.conditional_formatting.add(f'H3:H{2+rows}', CellIsRule(operator='equal', formula=['"SC"'], fill=PatternFill('solid', fgColor=ORANGE)))
ws.freeze_panes = 'D3'

ws = wb.create_sheet('汇总')
title(ws, 1, '自动汇总', 4)
header(ws, 2, ['统计项', '数量', '说明', ''], [24, 10, 50, 4])
stats = [
    ('工序总数', '=COUNTA(过程流程图!C3:C32)', ''),
    ('特殊特性工序数', '=COUNTIF(过程流程图!H3:H32,"CC")+COUNTIF(过程流程图!H3:H32,"SC")', ''),
    ('检验点数量', '=COUNTIF(过程流程图!D3:D32,"检验")', ''),
    ('返工工序数', '=COUNTIF(过程流程图!D3:D32,"返工")', '有返工必须画回路'),
    ('漏填下一步的工序数', '=SUMPRODUCT((过程流程图!C3:C32<>"")*(过程流程图!L3:L32=""))', '末道工序可空'),
]
for i, (name, formula, note) in enumerate(stats, start=3):
    ws.cell(row=i, column=1, value=name).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=formula); c.fill = CALCFILL
    c.alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=3, value=note)
box(ws, 2, 1, 2 + len(stats), 3)

wb.save(ROOT / 'T16-过程流程图.xlsx')
print('T16 saved')

# =====================================================================
# 示例
# =====================================================================
# T13 示例
wb = load_workbook(ROOT / 'T13-特殊特性清单.xlsx')
ws = wb['特殊特性清单']
rows_data = [
    (1, 'CC-01', '精镗主销孔', '孔径 φ30.00±0.10', '尺寸', 'φ30.00±0.10', 'CC', '图纸', 'DWG-2201 关键尺寸表', 'PFMEA-05 / CP-03', '张工', '安全件配合'),
    (2, 'CC-02', '精镗主销孔', '同轴度 ≤0.05', '尺寸', '≤0.05', 'CC', '客户要求', 'CSR 第 4.2 条', 'PFMEA-06 / CP-04', '张工', '影响转向'),
    (3, 'SC-01', '来料检验', '毛坯同轴度 ≤0.08', '尺寸', '≤0.08', 'SC', '图纸', 'DWG-2201', 'PFMEA-01 / CP-01', '李工', ''),
    (4, 'SC-02', '铰孔', '孔径 φ30.00±0.05', '尺寸', 'φ30.00±0.05', 'SC', 'DFMEA', 'DFMEA-07 严重度 8', 'PFMEA-08 / CP-05', '王工', ''),
    (5, '—', '清洗', '清洁度 ≤5mg', '性能', '≤5mg', '—', '客户要求', 'CSR 5.1', '', '李工', '一般特性'),
]
for i, row in enumerate(rows_data, start=3):
    for j, v in enumerate(row, start=1):
        ws.cell(row=i, column=j, value=v)
wb.save(ROOT / 'T13-特殊特性清单-示例.xlsx')

# T14 示例（PFMEA 3 行）
wb = load_workbook(ROOT / 'T14-FMEA.xlsx')
ws = wb['PFMEA']
ws['B3'] = 'KN-2201 转向节'
ws['F3'] = 'PFMEA-2201-001'
ws['J3'] = 'v1.0 / 2026-11-20'
ws['N3'] = '质量、工艺、生产'
rows_data = [
    (1, '精镗主销孔', '孔径 φ30.00±0.10', '孔径超上限', '装配干涉，客户停线', 9, '刀补错误/刀具磨损', 4,
     '刀具寿命管理、首件确认', '每 2 小时抽检 5 件', 5, '', 'H',
     '增加在线测量；刀具寿命到 80% 预警', '工艺', '2026-12-15', 9, 3, 3, 'M'),
    (2, '精镗主销孔', '同轴度 ≤0.05', '同轴度超差', '转向卡滞，安全风险', 10, '夹具定位面磨损', 5,
     '夹具定期点检（月度）', 'CMM 每批抽检', 4, '', 'H',
     '夹具定位面改为硬质合金；点检改周度', '设备', '2026-12-10', 10, 3, 3, 'M'),
    (3, '来料检验', '毛坯同轴度 ≤0.08', '毛坯同轴度超差', '加工余量不足，废品', 7, '供应商铸造偏心', 5,
     '供应商能力协议约束', '每批抽检 5 件', 3, '', 'M',
     '要求供应商提供 Cpk 数据；加严来料抽检', 'SQA', '2026-12-20', 7, 4, 3, 'M'),
]
for i, row in enumerate(rows_data, start=6):
    for j, v in enumerate(row, start=1):
        ws.cell(row=i, column=j, value=v)
wb.save(ROOT / 'T14-FMEA-示例.xlsx')

# T16 示例
wb = load_workbook(ROOT / 'T16-过程流程图.xlsx')
ws = wb['过程流程图']
rows_data = [
    (1, 'OP10', '来料检验', '检验', '铸件毛坯', '合格毛坯', '检具 G-002', 'SC', '抽检 5 件/批', 'IQC 记录', '检验员', 2),
    (2, 'OP20', '粗车外圆', '加工', '合格毛坯', '半成品', 'CNC-01', '—', '巡检', '首件记录', '操作员', 3),
    (3, 'OP30', '精镗主销孔', '加工', '半成品', '半成品', 'CNC-02', 'CC', 'SPC（Xbar-R）', '控制图', '操作员', 4),
    (4, 'OP40', '铰孔', '加工', '半成品', '半成品', '铰孔机', 'SC', '首件确认', '首件记录', '操作员', 5),
    (5, 'OP50', '清洗', '加工', '半成品', '清洁件', '清洗机', '—', '巡检', '清洁度记录', '操作员', 6),
    (6, 'OP60', '终检', '检验', '清洁件', '成品', 'CMM', 'CC', '100% 检验', '终检记录', '检验员', 7),
    (7, 'OP70', '包装入库', '存储', '成品', '待发运', '包装线', '—', '抽检', '入库单', '仓管', ''),
    (8, 'R10', '返工（孔径超差）', '返工', '不合格品', '返工件', '返修台', 'CC', '100% 复检', '返工记录', '工艺', 6),
]
for i, row in enumerate(rows_data, start=3):
    for j, v in enumerate(row, start=1):
        ws.cell(row=i, column=j, value=v)
wb.save(ROOT / 'T16-过程流程图-示例.xlsx')

print('examples saved')
print('files:', sorted(p.name for p in ROOT.glob('T1[346]*.xlsx')))
