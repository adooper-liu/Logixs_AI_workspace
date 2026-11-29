# 生成试点执行包：Gate 检查表 + 周报模板
import subprocess
import sys

try:
    from openpyxl import Workbook
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'openpyxl'])
    from openpyxl import Workbook
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

from pathlib import Path

OUT = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\试点\试点执行包')
OUT.mkdir(parents=True, exist_ok=True)

NAVY = '1F4E79'
YELLOW = 'FFF2CC'; GREY = 'F2F2F2'; GREEN = 'C6EFCE'; RED = 'FFC7CE'
thin = Side(style='thin', color='BFBFBF')
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HFONT = Font(color='FFFFFF', bold=True, size=10)
HFILL = PatternFill('solid', fgColor=NAVY)
INPUTFILL = PatternFill('solid', fgColor=YELLOW)
CALCFILL = PatternFill('solid', fgColor=GREY)


def title(ws, row, text, ncols=8):
    ws.cell(row=row, column=1, value=text).font = Font(bold=True, size=14, color=NAVY)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    ws.row_dimensions[row].height = 24


def header(ws, row, cols, widths=None, height=34):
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


# =====================================================================
# Gate 检查表
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
title(ws, 1, 'KN-2201 试点 · Gate 检查表', 6)
lines = [
    '',
    '用途：双周 Gate 评审时逐项对照，判定“能否进入下一阶段”。',
    '规则：',
    '· 每个 Gate 的所有检查项均为“通过”，方可进入下一阶段；',
    '· 出现“不通过”的，须写明整改措施与复评日期；',
    '· 证据栏必须填可打开的文件编号/路径，不能用“已完成”代替。',
    '',
    'Gate 与时间：',
    'Gate 1（第 6 周）MSA 完成；Gate 2（第 8 周）稳定性；Gate 3（第 10 周）基线锁定；',
    'Gate 4（第 12 周）改善验证；Gate 5（第 14 周）试点验收。',
]
for i, t in enumerate(lines, start=2):
    ws.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True, vertical='top')
    ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=6)
    ws.row_dimensions[i].height = 26 if t else 8
ws.column_dimensions['A'].width = 110

ws = wb.create_sheet('Gate检查表')
title(ws, 1, 'Gate 检查表（逐项判定）', 7)
header(ws, 2, ['Gate', '序号', '检查项', '通过标准', '证据/文件编号', '责任人', '结果'],
       [8, 6, 40, 34, 26, 10, 10])

items = [
    ('Gate 1', 'MSA 研究完成（3 人 × 10 件 × 3 次）', '数据齐全、取件覆盖公差', 'T02 报告'),
    ('Gate 1', 'GR&R 判定', '%GRR<10%（10–30% 需书面理由）', 'T02 结论页'),
    ('Gate 1', '偏倚/线性（如适用）', '偏倚 CI 含 0；线性 P>0.05', 'MSA 补充页'),
    ('Gate 1', 'MSA 报告归档', '含数据、结论、改进方向', 'T02 文件'),
    ('Gate 2', '控制图上线', 'CC/SC 特性均有控制图', 'T03 + 图形'),
    ('Gate 2', '反应计划', '8 条规则有动作/责任人/时限', 'T03 卡'),
    ('Gate 2', '连续 4 周无未处理判异', '判异均有记录与处置', '异常记录'),
    ('Gate 3', '采集 ≥25 子组（或 300 件连续）', '数据完整、有追溯字段', 'T01 数据'),
    ('Gate 3', '能力计算', 'Cp/Cpk/Pp/Ppk 齐全', 'T04 报告'),
    ('Gate 3', '目标锁定', '基线数字确认、目标经发起人批准', '会议纪要'),
    ('Gate 4', '根因证据', '分层 + 假设检验，结论可复现', 'T06 的 D4'),
    ('Gate 4', '措施实施', '完成并有记录（设备/工艺/文件）', '措施记录'),
    ('Gate 4', '能力复测', 'Cpk 有可测提升', 'T04 复测'),
    ('Gate 4', '文件更新', 'PFMEA/控制计划/作业指导书同步', 'T15/T14'),
    ('Gate 5', 'Cpk ≥1.33（孔径）', '连续 3 批复测', '能力报告'),
    ('Gate 5', 'PPM 降 50%', '客户端 3 个月滚动', '客户记分卡'),
    ('Gate 5', 'GR&R <10%', '复测通过', 'T02 复测'),
    ('Gate 5', 'PPAP 能力包提交', '五段齐全、客户接受', 'T05'),
    ('Gate 5', '经验教训入库', '至少 3 条落到 DFMEA/控制计划', 'T12'),
    ('Gate 5', '复制检查表通过', '20 项全过或例外批准', '复制检查表'),
]
r = 3
gate_counts = {}
for g, item, std, ev in items:
    ws.cell(row=r, column=1, value=g).alignment = Alignment(horizontal='center')
    ws.cell(row=r, column=2, value=r - 2).alignment = Alignment(horizontal='center')
    ws.cell(row=r, column=3, value=item).alignment = Alignment(wrap_text=True, vertical='top')
    ws.cell(row=r, column=4, value=std).alignment = Alignment(wrap_text=True, vertical='top')
    ws.cell(row=r, column=5, value=ev).alignment = Alignment(wrap_text=True, vertical='top')
    ws.cell(row=r, column=6).fill = INPUTFILL
    ws.cell(row=r, column=7).fill = INPUTFILL
    gate_counts[g] = gate_counts.get(g, 0) + 1
    r += 1
last = r - 1
box(ws, 2, 1, last, 7)

dv = DataValidation(type='list', formula1='"通过,不通过,待定"', allow_blank=True)
ws.add_data_validation(dv); dv.add(f'G3:G{last}')
ws.conditional_formatting.add(f'G3:G{last}', CellIsRule(operator='equal', formula=['"通过"'], fill=PatternFill('solid', fgColor=GREEN)))
ws.conditional_formatting.add(f'G3:G{last}', CellIsRule(operator='equal', formula=['"不通过"'], fill=PatternFill('solid', fgColor=RED)))
ws.freeze_panes = 'C3'

ws = wb.create_sheet('汇总')
title(ws, 1, 'Gate 汇总（自动判定）', 5)
header(ws, 2, ['Gate', '检查项数', '通过数', '通过率', '结论'], [10, 10, 10, 10, 34])
gates = ['Gate 1', 'Gate 2', 'Gate 3', 'Gate 4', 'Gate 5']
for i, g in enumerate(gates, start=3):
    ws.cell(row=i, column=1, value=g)
    ws.cell(row=i, column=2, value=gate_counts.get(g, 0)).fill = CALCFILL
    ws.cell(row=i, column=3, value=f'=COUNTIFS(Gate检查表!A3:A{last},"{g}",Gate检查表!G3:G{last},"通过")').fill = CALCFILL
    ws.cell(row=i, column=4, value=f'=IF(B{i}=0,"",C{i}/B{i})').fill = CALCFILL
    ws.cell(row=i, column=4).number_format = '0%'
    ws.cell(row=i, column=5, value=f'=IF(B{i}=0,"待填",IF(C{i}=B{i},"通过，可进入下一阶段",IF(C{i}=0,"未开始","未通过，需整改")))').fill = CALCFILL
box(ws, 2, 1, 7, 5)

wb.save(OUT / 'Gate检查表.xlsx')
print('Gate saved')

# =====================================================================
# 周报模板
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
title(ws, 1, 'KN-2201 试点周报模板', 6)
lines = [
    '',
    '用途：每周一站会前 30 分钟填完，站会只对照本表过一遍。',
    '',
    '填写规则：',
    '· 本周重点最多 3 条，写“做了什么”，不写“推进中”；',
    '· 完成率 = 本周计划完成项 / 计划项；',
    '· 指标每周更新，没有新数据就填“无更新”，不要留空；',
    '· 问题必须写“需要谁、什么时候解决”，否则不算记录。',
]
for i, t in enumerate(lines, start=2):
    ws.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True, vertical='top')
    ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=6)
    ws.row_dimensions[i].height = 26 if t else 8
ws.column_dimensions['A'].width = 100

ws = wb.create_sheet('周报')
title(ws, 1, '试点周报（12 周）', 10)
header(ws, 2, ['周次', '开始日期', '本周重点（≤3 条）', '完成率', 'GR&R%', 'Cpk', '客户端 PPM',
               '主要问题（需谁/何时）', '下周计划', '填报人'],
       [6, 12, 40, 9, 9, 8, 12, 34, 36, 9])

weeks = [
    ('W05', '第 5 周', '数据接入；跑 GR&R；确认基线'),
    ('W06', '第 6 周', 'GR&R 整改复测；控制图上线'),
    ('W07', '第 7 周', '反应计划张贴；异常记录启动'),
    ('W08', '第 8 周', '能力基线；Gate 3 评审'),
    ('W09', '第 9 周', '分层与根因分析'),
    ('W10', '第 10 周', '控制计划更新；改善措施实施'),
    ('W11', '第 11 周', '能力复测；PPAP 能力包'),
    ('W12', '第 12 周', '验收；经验教训；Gate 5'),
    ('W13', '第 13 周', '第二个件复制启动'),
    ('W14', '第 14 周', '复制件 MSA'),
    ('W15', '第 15 周', '复制件能力'),
    ('W16', '第 16 周', '复制件验收；复盘'),
]
for i, (wk, label, focus) in enumerate(weeks, start=3):
    ws.cell(row=i, column=1, value=wk).alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=2, value=label)
    ws.cell(row=i, column=3, value=focus).alignment = Alignment(wrap_text=True, vertical='top')
    for c in [4, 5, 6, 7, 8, 9, 10]:
        ws.cell(row=i, column=c).fill = INPUTFILL
    ws.cell(row=i, column=4).number_format = '0%'
    ws.cell(row=i, column=8).alignment = Alignment(wrap_text=True, vertical='top')
    ws.cell(row=i, column=9).alignment = Alignment(wrap_text=True, vertical='top')
box(ws, 2, 1, 14, 10)

ws.conditional_formatting.add('D3:D14', CellIsRule(operator='lessThan', formula=['0.8'], fill=PatternFill('solid', fgColor=RED)))
ws.conditional_formatting.add('D3:D14', CellIsRule(operator='greaterThanOrEqual', formula=['0.8'], fill=PatternFill('solid', fgColor=GREEN)))

ws = wb.create_sheet('指标趋势')
title(ws, 1, '指标补充录入（用于画趋势）', 7)
header(ws, 2, ['周次', 'GR&R%', 'Cpk', 'Ppk', 'PPM', '控制图判异次数', '备注'],
       [8, 10, 8, 8, 10, 14, 30])
for i in range(3, 15):
    ws.cell(row=i, column=1, value=weeks[i - 3][0]).alignment = Alignment(horizontal='center')
    for c in range(2, 8):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 14, 7)

wb.save(OUT / '周报模板.xlsx')
print('weekly saved')
