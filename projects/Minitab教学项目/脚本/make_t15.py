# 生成 T15 控制计划（模板 + 示例）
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

OUT = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板\T15-控制计划.xlsx')
OUT.parent.mkdir(parents=True, exist_ok=True)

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


def header(ws, row, cols, widths=None, height=42):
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


def notes(ws, ttl, lines, width=115):
    title(ws, 1, ttl, 6)
    for i, t in enumerate(lines, start=2):
        ws.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True, vertical='top')
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=6)
        ws.row_dimensions[i].height = 28 if t else 8
    ws.column_dimensions['A'].width = width


wb = Workbook()

# ---------------- 说明 ----------------
ws = wb.active; ws.title = '说明'
notes(ws, 'T15 控制计划 · 使用说明', [
    '',
    '用途：控制计划是 APQP 阶段 3（过程设计）的产出、阶段 4（确认）的依据、量产执行的准则。',
    '它向上接 PFMEA，向下决定 SPC 测什么、能力算什么、出了问题怎么办。',
    '',
    '列的含义（AIAG 控制计划惯例）：',
    '· 特殊特性分类：CC（安全/法规）、SC（重要），来自图纸、FMEA 与客户要求；',
    '· 规格/公差：从图纸或客户规范抄，不要自己算；',
    '· 测量方法/量具：写清量具编号与精度（分辨率 ≤ 公差 1/10）；',
    '· 样本容量 + 抽样频次：必须写依据（见「抽样频次依据」页），不能拍脑袋；',
    '· 控制方法：SPC / 首件 / 巡检 / 防错 / 100% 检验 / 免检；',
    '· 反应计划：超差或判异时谁在多久内做什么（见「反应计划库」页）；',
    '· 责任人/记录：写岗位，不写个人。',
    '',
    '填写顺序：',
    '1. 「控制计划」页先填表头（零件、客户、图纸版本、小组、日期）。',
    '2. 按过程流程图逐工序填一行；有产品/过程特性的才需要控制。',
    '3. 特殊特性行必须填：规格、量具、样本、频次、控制方法、反应计划，缺一不可。',
    '4. 用「抽样频次依据」页校准频次，用「反应计划库」页补齐处置动作。',
    '5. 提交前跑一次底部自检（特殊特性行是否完整、是否有空列）。',
    '',
    '常见退回原因：控制计划与现场不一致、抽样频次无依据、反应计划只写“通知主管”。',
])

# ---------------- 控制计划 ----------------
ws = wb.create_sheet('控制计划')
title(ws, 1, '控制计划（Control Plan）', 17)

# 表头信息
info = [
    ('零件号', '', '零件名称', '', '客户/项目', '', '图纸版本', ''),
    ('供方名称', '', '供方代码', '', '控制计划编号', '', '版本/日期', ''),
    ('核心小组', '', '', '', '编制/日期', '', '批准/日期', ''),
]
r = 3
for row in info:
    ws.cell(row=r, column=1, value=row[0]).font = Font(bold=True, size=9)
    ws.cell(row=r, column=2, value=row[1]).fill = INPUTFILL
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=4)
    ws.cell(row=r, column=5, value=row[2]).font = Font(bold=True, size=9)
    ws.cell(row=r, column=6, value=row[3]).fill = INPUTFILL
    ws.merge_cells(start_row=r, start_column=6, end_row=r, end_column=8)
    ws.cell(row=r, column=9, value=row[4]).font = Font(bold=True, size=9)
    ws.cell(row=r, column=10, value=row[5]).fill = INPUTFILL
    ws.merge_cells(start_row=r, start_column=10, end_row=r, end_column=12)
    ws.cell(row=r, column=13, value=row[6]).font = Font(bold=True, size=9)
    ws.cell(row=r, column=14, value=row[7]).fill = INPUTFILL
    ws.merge_cells(start_row=r, start_column=14, end_row=r, end_column=17)
    r += 1

cols = ['序号', '工序/过程步骤', '机器/设备/工装', '特性编号', '产品特性', '过程特性', '特殊特性',
        '规格/公差', '测量方法/量具', '样本容量', '抽样频次', '控制方法', '反应计划', '责任人', '记录表单',
        '', '']
widths = [5, 18, 16, 8, 14, 14, 9, 14, 18, 9, 12, 11, 30, 9, 14, 4, 4]
header(ws, 7, cols, widths, height=40)

rows = 30
for i in range(8, 8 + rows):
    ws.cell(row=i, column=1, value=i - 7).alignment = Alignment(horizontal='center')
    for c in range(2, 16):
        ws.cell(row=i, column=c).fill = INPUTFILL
    ws.cell(row=i, column=2).alignment = Alignment(wrap_text=True, vertical='top')
    ws.cell(row=i, column=13).alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 7, 1, 7 + rows, 15)

# 自检区
chk = 7 + rows + 2
ws.cell(row=chk, column=2, value='自检').font = Font(bold=True, size=11, color=NAVY)
checks = [
    ('特殊特性行数', f'=COUNTIF(G8:G{7+rows},"CC")+COUNTIF(G8:G{7+rows},"SC")'),
    ('特殊特性行缺项数', f'=SUMPRODUCT((G8:G{7+rows}<>"")*(G8:G{7+rows}<>"—")*((H8:H{7+rows}="")+(I8:I{7+rows}="")+(J8:J{7+rows}="")+(K8:K{7+rows}="")+(L8:L{7+rows}="")+(M8:M{7+rows}="")>0))'),
    ('结论', f'=IF(C{chk+2}=0,"通过","有缺项，需补齐")'),
]
for i, (name, formula) in enumerate(checks, start=chk + 1):
    ws.cell(row=i, column=2, value=name).font = Font(bold=True)
    c = ws.cell(row=i, column=3, value=formula); c.fill = CALCFILL
    c.alignment = Alignment(horizontal='center')

dv_cc = DataValidation(type='list', formula1='"CC,SC,—"', allow_blank=True)
dv_method = DataValidation(type='list', formula1='"SPC,首件确认,巡检,防错,100%检验,免检"', allow_blank=True)
ws.add_data_validation(dv_cc); dv_cc.add(f'G8:G{7+rows}')
ws.add_data_validation(dv_method); dv_method.add(f'L8:L{7+rows}')
ws.conditional_formatting.add(f'G8:G{7+rows}', CellIsRule(operator='equal', formula=['"CC"'], fill=PatternFill('solid', fgColor=RED)))
ws.conditional_formatting.add(f'G8:G{7+rows}', CellIsRule(operator='equal', formula=['"SC"'], fill=PatternFill('solid', fgColor=ORANGE)))

# 打印：A3 横向
ws.page_setup.orientation = 'landscape'
ws.page_setup.paperSize = 8   # A3
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.page_setup.fitToWidth = 1
ws.freeze_panes = 'B8'

# ---------------- 抽样频次依据 ----------------
ws = wb.create_sheet('抽样频次依据')
title(ws, 1, '抽样频次依据（防止“拍脑袋”）', 5)
header(ws, 2, ['风险等级', '适用情形', '建议样本容量', '建议频次', '依据/说明'],
       [14, 34, 16, 20, 40])
data = [
    ('CC 安全/法规', '失效可能导致人身伤害或法规不符', '5 件', '每 2 小时 + 每批首件', '过程能力需 Ppk≥1.67，失控即停线'),
    ('SC 重要', '影响装配、性能或客户抱怨', '5 件', '每 4 小时 + 每批首件', 'Cpk≥1.33；连续 3 批稳定可放宽'),
    ('一般特性', '外观、非关键尺寸', '3–5 件', '每班 1 次', '按历史 PPM 调整'),
    ('新工艺/新设备', '试产阶段或 4M 变更后', '5 件', '每 1 小时（前 3 批）', '稳定后转常规频次'),
    ('高 PPM 历史', '过去 6 个月有客户投诉', '5 件', '每 2 小时', '直到连续 3 个月达标'),
]
for i, row in enumerate(data, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(data), 5)

# ---------------- 反应计划库 ----------------
ws = wb.create_sheet('反应计划库')
title(ws, 1, '反应计划库（可直接抄到控制计划）', 5)
header(ws, 2, ['触发情形', '第一动作', '第二动作', '时限', '记录'],
       [24, 34, 34, 12, 20])
actions = [
    ('单点超出控制限', '停线；隔离上次合格点以来产品', '查人机料法环；通知工艺', '15 分钟', '异常处置单'),
    ('连续 9 点同侧', '暂停放行；加密抽样', '查换刀/换批/参数变更', '2 小时', '控制图备注'),
    ('连续 6 点趋势', '检查刀具寿命/温升；调整补偿', '首件确认后恢复', '4 小时', '刀具记录'),
    ('测量值超规格', '100% 分选；隔离不合格品', '启动 8D；通知客户（如需）', '立即', '不合格品记录'),
    ('GR&R>30%', '暂停使用该量具数据', '整改量具/夹持/手法后重测', '3 个工作日', 'MSA 报告'),
    ('来料批次异常', '隔离该批；通知 SQA', '供应商 8D；加严检验', '立即', '来料检验记录'),
]
for i, row in enumerate(actions, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(actions), 5)

# ---------------- 版本记录 ----------------
ws = wb.create_sheet('版本记录')
title(ws, 1, '版本与变更记录', 5)
header(ws, 2, ['版本', '日期', '变更内容', '变更原因', '批准人'], [10, 14, 40, 30, 12])
for i in range(3, 13):
    for c in range(1, 6):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 12, 5)

wb.save(OUT)
print('saved', OUT)

# ============ 示例：KN-2201 ============
wb = load_workbook(OUT)
ws = wb['控制计划']
head = {
    'B3': 'KN-2201', 'F3': '转向节', 'J3': '客户A（欧系）/ 项目X', 'N3': 'DWG-2201 / C',
    'B4': '本厂', 'F4': 'SUP-0001', 'J4': 'CP-2201-001', 'N4': 'v1.0 / 2026-11-25',
    'B5': '质量、工艺、生产、SQE', 'F5': '张工 / 2026-11-20', 'J5': '李工 / 2026-11-22',
}
for k, v in head.items():
    ws[k] = v

rows_data = [
    (1, '来料检验（毛坯）', '检具/卡尺', 'P-01', '毛坯同轴度', '—', 'SC', '≤0.08', '专用检具 G-002', '5 件', '每批', '巡检', '超差隔离该批，通知 SQA', '检验员', 'IQC 记录'),
    (2, '粗车外圆', 'CNC-01', 'P-02', '外圆直径', '—', '—', 'φ45±0.10', '数显卡尺 G-001', '3 件', '每 2 小时', '巡检', '调整刀补，复测', '操作员', '首件记录'),
    (3, '精镗主销孔', 'CNC-02', 'P-03', '孔径', '主轴转速', 'CC', 'φ30.00±0.10', '数显卡尺 G-001', '5 件', '每 2 小时', 'SPC', '停线隔离，查刀补与夹具，见 T03', '操作员', 'Xbar-R 图'),
    (4, '精镗主销孔', 'CNC-02', 'P-04', '同轴度', '夹具定位面', 'CC', '≤0.05', 'CMM / 专用检具', '5 件', '每 2 小时', 'SPC', '停线隔离，查夹具磨损，见 T03', '操作员', 'I-MR 图'),
    (5, '铰孔', '铰孔机', 'P-05', '孔径', '—', 'SC', 'φ30.00±0.05', '内径千分尺 G-003', '5 件', '每批首件', '首件确认', '换铰刀，复测首件', '操作员', '首件记录'),
    (6, '清洗', '清洗机', '—', '清洁度', '—', '—', '≤5mg', '清洁度检测', '1 件', '每班', '巡检', '重新清洗，记录', '检验员', '清洁度记录'),
    (7, '终检', 'CMM', 'P-06', '同轴度', '—', 'CC', '≤0.05', 'CMM（100%）', '100%', '每件', '100%检验', '隔离超差品，启动 8D', '检验员', '终检记录'),
]
for i, row in enumerate(rows_data, start=8):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.alignment = Alignment(wrap_text=True, vertical='top')

ws = wb['版本记录']
for i, row in enumerate([
    ('v1.0', '2026-11-20', '初版发布，含 7 道工序、4 个特殊特性', '新项目 PPAP', '李工'),
], start=3):
    for j, v in enumerate(row, start=1):
        ws.cell(row=i, column=j, value=v)

ex = OUT.with_name('T15-控制计划-示例.xlsx')
wb.save(ex)
print('example saved', ex)
