# 生成 T08 4M 变更通知 + T09 供应商能力协议（含示例）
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
NAVY = '1F4E79'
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
# T08 4M 变更通知
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes(ws, 'T08 4M 变更通知 · 使用说明', [
    '',
    '用途：人（Man）、机（Machine）、料（Material）、法（Method）变更的评估、通知与验证记录。',
    '4M 变更未通知客户，是汽车行业最常见的重大不符合项之一——轻则返工 PPAP，重则停线索赔。',
    '',
    '使用步骤：',
    '1. 「变更申请」填变更前后内容、原因、涉及特性、风险等级与是否需要客户批准/重提 PPAP。',
    '2. 「客户通知」登记每个客户的通知日期、方式、回复与批准日期。',
    '3. 「验证计划」列出验证项目（能力/尺寸/性能）、样本、接受标准与结果。',
    '4. 「变更台账」累积记录，便于审核时快速调取。',
    '',
    '判定要点：',
    '· 涉及特殊特性（CC/SC）或影响客户装配/性能 → 风险“高”，必须客户批准。',
    '· 变更后需重新做 MSA（若测量方法变）与能力研究（若过程变）。',
    '· 客户批准前不得批量供货（除客户书面同意试装）。',
])

ws = wb.create_sheet('变更申请')
title(ws, 1, '4M 变更申请与评估', 4)
header(ws, 2, ['项目', '内容', '项目', '内容'], [20, 40, 20, 40])
fields = [
    ('变更编号', 'MV-2026-001', '申请日期', '2026-11-25'),
    ('零件号 / 名称', '', '客户 / 项目', ''),
    ('变更类型', '', '涉及特性', ''),
    ('变更前', '', '变更后', ''),
    ('变更原因', '', '是否特殊特性', ''),
    ('风险等级', '', '是否需客户批准', ''),
    ('是否需重提 PPAP', '', '预计实施日期', ''),
    ('申请人', '', '批准人 / 日期', ''),
]
r = 3
for a, b, c, d in fields:
    ws.cell(row=r, column=1, value=a).font = Font(bold=True)
    ws.cell(row=r, column=2, value=b).fill = INPUTFILL
    ws.cell(row=r, column=3, value=c).font = Font(bold=True)
    ws.cell(row=r, column=4, value=d).fill = INPUTFILL
    r += 1
box(ws, 2, 1, r - 1, 4)

dv_type = DataValidation(type='list', formula1='"人(Man),机(Machine),料(Material),法(Method),测(Measurement),环(Environment)"', allow_blank=True)
dv_risk = DataValidation(type='list', formula1='"高,中,低"', allow_blank=True)
dv_yn = DataValidation(type='list', formula1='"是,否"', allow_blank=True)
ws.add_data_validation(dv_type); dv_type.add('B5')
ws.add_data_validation(dv_risk); dv_risk.add('B8')
ws.add_data_validation(dv_yn); dv_yn.add('D8'); dv_yn.add('B9')
ws.add_data_validation(dv_yn); dv_yn.add('D6')

ws = wb.create_sheet('客户通知')
title(ws, 1, '客户通知与批准记录', 7)
header(ws, 2, ['客户', '通知日期', '通知方式', '客户回复', '批准日期', '附件编号', '状态'],
       [16, 14, 14, 24, 14, 14, 12])
for i in range(3, 13):
    for c in range(1, 8):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 12, 7)
dv_way = DataValidation(type='list', formula1='"邮件,客户系统,会议,正式函件"', allow_blank=True)
dv_stat = DataValidation(type='list', formula1='"待通知,待回复,已批准,被拒"', allow_blank=True)
ws.add_data_validation(dv_way); dv_way.add('C3:C12')
ws.add_data_validation(dv_stat); dv_stat.add('G3:G12')
ws.conditional_formatting.add('G3:G12', CellIsRule(operator='equal', formula=['"已批准"'], fill=PatternFill('solid', fgColor=GREEN)))
ws.conditional_formatting.add('G3:G12', CellIsRule(operator='equal', formula=['"待回复"'], fill=PatternFill('solid', fgColor=ORANGE)))
ws.conditional_formatting.add('G3:G12', CellIsRule(operator='equal', formula=['"被拒"'], fill=PatternFill('solid', fgColor=RED)))

ws = wb.create_sheet('验证计划')
title(ws, 1, '变更后验证计划', 7)
header(ws, 2, ['验证项目', '方法', '样本量', '接受标准', '结果', '结论', '责任人 / 日期'],
       [18, 22, 10, 28, 18, 12, 18])
for i in range(3, 13):
    for c in range(1, 8):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 12, 7)
dv_res = DataValidation(type='list', formula1='"通过,不通过,进行中"', allow_blank=True)
ws.add_data_validation(dv_res); dv_res.add('F3:F12')
ws.conditional_formatting.add('F3:F12', CellIsRule(operator='equal', formula=['"通过"'], fill=PatternFill('solid', fgColor=GREEN)))
ws.conditional_formatting.add('F3:F12', CellIsRule(operator='equal', formula=['"不通过"'], fill=PatternFill('solid', fgColor=RED)))

ws = wb.create_sheet('变更台账')
title(ws, 1, '变更台账（累积记录）', 9)
header(ws, 2, ['编号', '日期', '零件号', '类型', '简述', '风险', '客户批准', 'PPAP 重提', '状态'],
       [12, 12, 12, 12, 36, 8, 12, 12, 12])
for i in range(3, 23):
    for c in range(1, 10):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 22, 9)

wb.save(ROOT / 'T08-4M变更通知.xlsx')
print('T08 saved')


# =====================================================================
# T09 供应商能力协议
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes(ws, 'T09 供应商能力协议 · 使用说明', [
    '',
    '用途：把“能力要求 + 数据提交 + 考核处置”写进与 Tier-2 的协议，让来料波动可管理、可追责。',
    '',
    '使用步骤：',
    '1. 「协议信息」填协议编号、供应商、零件、客户/项目、生效期。',
    '2. 「能力要求」逐特性写明规格、Ppk/Cpk 门槛、测量方法与抽样频次。',
    '3. 「数据提交」约定月度/季度提交项与格式，明确逾期处理。',
    '4. 「考核与处置」写清 PPM 超标、能力不达标、审核不符合时的分级措施。',
    '5. 双方签署后作为采购合同附件。',
    '',
    '原则：',
    '· 门槛与口径必须与本厂对客户的口径一致（否则上游达标、下游仍超标）。',
    '· 数据必须可追溯（件号/批次/时间），否则无法用于索赔与改善。',
    '· 协议不是罚则清单，而是共同改进的基线。',
])

ws = wb.create_sheet('协议信息')
title(ws, 1, '供应商能力协议 · 基本信息', 4)
header(ws, 2, ['项目', '内容', '项目', '内容'], [20, 36, 20, 36])
info = [
    ('协议编号', 'SQA-2026-001', '签订日期', ''),
    ('供应商名称', '', '供应商代码', ''),
    ('零件号 / 名称', '', '供货类型', ''),
    ('适用客户 / 项目', '', '年用量', ''),
    ('生效日期', '', '有效期至', ''),
    ('本厂对接人', '', '供应商对接人', ''),
]
r = 3
for a, b, c, d in info:
    ws.cell(row=r, column=1, value=a).font = Font(bold=True)
    ws.cell(row=r, column=2, value=b).fill = INPUTFILL
    ws.cell(row=r, column=3, value=c).font = Font(bold=True)
    ws.cell(row=r, column=4, value=d).fill = INPUTFILL
    r += 1
box(ws, 2, 1, r - 1, 4)

ws = wb.create_sheet('能力要求')
title(ws, 1, '关键特性能力要求', 7)
header(ws, 2, ['特性', '规格', 'Ppk 门槛', 'Cpk 门槛', '测量方法', '抽样频次', '备注'],
       [18, 18, 10, 10, 22, 14, 20])
for i in range(3, 13):
    for c in range(1, 8):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 12, 7)

ws = wb.create_sheet('数据提交')
title(ws, 1, '数据与报告提交要求', 6)
header(ws, 2, ['提交项', '频次', '格式', '提交对象', '逾期处理', '备注'],
       [22, 12, 22, 16, 24, 20])
items = [
    ('过程能力报告（Cpk/Ppk）', '月度', 'Excel（T04 模板）+ 原始数据', '本厂 SQA', '暂停新订单评审', ''),
    ('客户端 PPM 与不良分析', '月度', 'Excel/PDF', '本厂 SQA', '要求 5 个工作日内补交', ''),
    ('MSA（GR&R）报告', '年度/变更后', 'PDF（T02 模板）', '本厂质量', '视为能力数据无效', ''),
    ('4M 变更通知', '变更前', 'T08 表单', '本厂 SQA', '变更不予承认', '未经批准不得供货'),
    ('8D 报告', '投诉后 48h', 'T06 模板', '本厂质量', '升级至采购', ''),
]
for i, row in enumerate(items, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.fill = INPUTFILL
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(items), 6)

ws = wb.create_sheet('考核与处置')
title(ws, 1, '考核与分级处置', 5)
header(ws, 2, ['触发情形', '等级', '处置措施', '期限', '责任方'], [30, 12, 40, 12, 14])
rules = [
    ('月度 PPM > 目标 2 倍', '预警', '提交原因分析与改进计划', '10 个工作日', '供应商'),
    ('连续 2 个月 PPM 超标', '整改', '现场审核 + 整改报告 + 加严检验', '30 天', '供应商/本厂'),
    ('关键特性 Cpk < 1.0', '整改', '100% 分选 + 能力提升计划', '30 天', '供应商'),
    ('GR&R > 30% 仍提交数据', '预警', '数据退回，限期重测', '15 天', '供应商'),
    ('未经批准 4M 变更', '暂停', '暂停供货资格，重新 PPAP', '按客户要求', '供应商'),
    ('连续 3 个月达标', '激励', '优先订单/免检评估', '—', '本厂'),
]
for i, row in enumerate(rules, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 2 + len(rules), 5)
dv_lv = DataValidation(type='list', formula1='"预警,整改,暂停,激励"', allow_blank=True)
ws.add_data_validation(dv_lv); dv_lv.add(f'B3:B{2+len(rules)}')
ws.conditional_formatting.add(f'B3:B{2+len(rules)}', CellIsRule(operator='equal', formula=['"暂停"'], fill=PatternFill('solid', fgColor=RED)))

ws = wb.create_sheet('签署')
title(ws, 1, '签署', 4)
header(ws, 2, ['方', '姓名/职务', '签字', '日期'], [20, 24, 24, 14])
for i, side in enumerate(['本厂（采购/质量）', '供应商（法人/授权代表）'], start=3):
    ws.cell(row=i, column=1, value=side).font = Font(bold=True)
    for c in [2, 3, 4]:
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 5, 4)

wb.save(ROOT / 'T09-供应商能力协议.xlsx')
print('T09 saved')

# =====================================================================
# 示例
# =====================================================================
wb = load_workbook(ROOT / 'T08-4M变更通知.xlsx')
ws = wb['变更申请']
vals = {
    'B3': 'MV-2026-001', 'D3': '2026-11-20',
    'B4': 'KN-2201 / 转向节', 'D4': '客户A（欧系）/ 项目X',
    'B5': '机(Machine)', 'D5': '同轴度',
    'B6': '原夹具定位面（磨损 0.02mm）', 'D6': '更换为新定位面（硬质合金）',
    'B7': '磨损导致同轴度漂移，Ppk 0.90', 'D7': '是（CC 安全特性）',
    'B8': '高', 'D8': '是',
    'B9': '是', 'D9': '2026-12-05',
    'B10': '张工（工艺）', 'D10': '李工（质量经理）/ 2026-11-21',
}
for k, v in vals.items():
    ws[k] = v
ws = wb['客户通知']
ws['A3'] = '客户A（欧系）'; ws['B3'] = '2026-11-21'; ws['C3'] = '邮件'
ws['D3'] = '同意变更，要求提交能力复测'; ws['E3'] = '2026-11-24'; ws['F3'] = 'ATT-0912'; ws['G3'] = '已批准'
ws = wb['验证计划']
rows = [
    ('同轴度能力复测', 'Ppk/Cpk（25 子组×5）', '125 件', 'Ppk ≥ 1.33', 'Ppk 1.35', '通过', '李娜 / 2026-12-03'),
    ('首件尺寸全检', 'CMM', '5 件', '全部在公差内', '合格', '通过', '王强 / 2026-12-02'),
    ('夹具重复性', 'GR&R（3×10×3）', '90 次测量', '%GRR < 10%', '8.9%', '通过', '李娜 / 2026-12-01'),
]
for i, row in enumerate(rows, start=3):
    for j, v in enumerate(row, start=1):
        ws.cell(row=i, column=j, value=v)
wb.save(ROOT / 'T08-4M变更通知-示例.xlsx')

wb = load_workbook(ROOT / 'T09-供应商能力协议.xlsx')
ws = wb['协议信息']
for k, v in {'B3': 'SQA-2026-001', 'D3': '2026-11-25', 'B4': '精铸件厂（Tier-2）', 'D4': 'SUP-0031',
             'B5': 'KN-2201 毛坯 / 转向节', 'D5': '铸件毛坯', 'B6': '客户A（欧系）/ 项目X', 'D6': '12 万件/年',
             'B7': '2026-12-01', 'D7': '2027-11-30', 'B8': '李娜', 'D8': '供应商质量工程师'}.items():
    ws[k] = v
ws = wb['能力要求']
rows = [
    ('同轴度', '≤0.05', 1.33, 1.33, '专用检具（CMM 复核）', '每批 5 件', 'CC 特性'),
    ('孔径', '30.00±0.10', 1.33, 1.33, '数显卡尺 0.001mm', '每批 5 件', ''),
    ('硬度', 'HB 220–250', 1.33, 1.33, '布氏硬度计', '每炉 3 件', '材料特性'),
]
for i, row in enumerate(rows, start=3):
    for j, v in enumerate(row, start=1):
        ws.cell(row=i, column=j, value=v)
wb.save(ROOT / 'T09-供应商能力协议-示例.xlsx')

print('examples saved')
print('total xlsx:', len(list(ROOT.glob('*.xlsx'))))
