# 生成 T03 控制图反应计划卡 + T05 PPAP 标准包（含示例）
import subprocess
import sys

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'openpyxl'])
    from openpyxl import Workbook, load_workbook
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

from pathlib import Path

ROOT = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板')
NAVY = '1F4E79'; BLUE = '2E75B6'
YELLOW = 'FFF2CC'; GREY = 'F2F2F2'; GREEN = 'E2EFDA'; RED = 'FFC7CE'
thin = Side(style='thin', color='BFBFBF')
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HFONT = Font(color='FFFFFF', bold=True, size=10)
HFILL = PatternFill('solid', fgColor=NAVY)
INPUTFILL = PatternFill('solid', fgColor=YELLOW)
CALCFILL = PatternFill('solid', fgColor=GREY)


def title_row(ws, row, text, ncols=6):
    ws.cell(row=row, column=1, value=text).font = Font(bold=True, size=14, color=NAVY)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    ws.row_dimensions[row].height = 24


def header(ws, row, cols, widths=None):
    for i, c in enumerate(cols, start=1):
        cell = ws.cell(row=row, column=i, value=c)
        cell.fill = HFILL; cell.font = HFONT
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


def notes_sheet(ws, title, lines, width=110):
    title_row(ws, 1, title, 5)
    for i, t in enumerate(lines, start=2):
        ws.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True, vertical='top')
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=5)
        ws.row_dimensions[i].height = 28 if t else 8
    ws.column_dimensions['A'].width = width


# =====================================================================
# T03 控制图反应计划卡
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes_sheet(ws, 'T03 控制图反应计划卡 · 使用说明', [
    '',
    '用途：为每个关键特性配一张“判异后怎么办”的现场卡。控制图没有反应计划，等于没做。',
    '步骤：',
    '1. 「反应计划卡」页填写基本信息（零件、特性、控制图类型、控制限、量具）。',
    '2. 按 8 条判异规则，逐条写清：可能原因、第一动作、责任人、时限、记录方式。',
    '3. 填写升级路径与恢复/放行条件，签字张贴在工位。',
    '4. 每次判异在「异常记录」页登记，形成闭环。',
    '',
    '原则：',
    '· 第一动作必须是“停线/隔离可疑品”，而不是“观察一下”。',
    '· 每条规则都要有责任人姓名与时限（分钟/小时），不能写“及时处理”。',
    '· 恢复条件要可验证（如“连续 5 组在控制限内且原因已消除”）。',
    '· 判异不等于产品超差，但必须处置并记录。',
])

ws = wb.create_sheet('反应计划卡')
title_row(ws, 1, '控制图反应计划卡', 6)
header(ws, 2, ['项目', '内容', '项目', '内容', '', ''], [18, 30, 18, 30, 8, 8])

info_pairs = [
    ('计划编号', 'RPC-2026-001', '版本/日期', 'v1.0 / 2026-11-01'),
    ('零件号 / 名称', 'KN-2201 / 转向节', '客户 / 项目', '客户A（欧系）/ 项目X'),
    ('关键特性', '主销孔孔径 φ30.00±0.10', '特性等级', 'CC（安全件）'),
    ('控制图类型', 'Xbar-R（n=5）', '抽样频次', '每 2 小时 / 每批首件'),
    ('规格限 LSL/USL', '29.90 / 30.10', '控制限 UCL/CL/LCL', '（按控制图填写）'),
    ('量具编号', 'G-001 / 0.001mm', 'GR&R', '8.9%（可接受）'),
    ('反应计划编制', '张工', '审核 / 批准', '李工 / 王经理'),
]
r = 3
for a, b, c, d in info_pairs:
    ws.cell(row=r, column=1, value=a).font = Font(bold=True)
    ws.cell(row=r, column=2, value=b).fill = INPUTFILL
    ws.cell(row=r, column=3, value=c).font = Font(bold=True)
    ws.cell(row=r, column=4, value=d).fill = INPUTFILL
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=6)
    r += 1

r += 1
ws.cell(row=r, column=1, value='判异规则与处置动作').font = Font(bold=True, size=12, color=NAVY)
r += 1
header(ws, r, ['检验', '规则', '可能原因', '第一动作（立即）', '责任人', '时限'], [8, 26, 30, 40, 12, 10])

rules = [
    ('1', '1 点超出 3σ 控制限', '换刀/换批/设备异常/测量错误', '停线；隔离上次合格点以来产品；通知工艺', '检验班长', '15 分钟'),
    ('2', '连续 9 点在中心线同侧', '均值偏移（刀具、材料批、参数）', '暂停放行；查换刀/换批/参数记录；加密抽样', '工艺工程师', '2 小时'),
    ('3', '连续 6 点递增或递减', '刀具磨损、温升、夹具松动', '检查刀具寿命与冷却；调整补偿；加首件确认', '工艺工程师', '4 小时'),
    ('4', '连续 14 点交替上下', '两班/两机/两批交替影响', '按班次/机台分层核对；统一作业方法', '质量工程师', '1 个班次'),
    ('5', '3 点中 2 点超出 2σ', '早期异常', '加密抽样至每小时；通知工艺观察', '检验班长', '1 小时'),
    ('6', '5 点中 4 点超出 1σ', '同上', '同上；准备停线条件', '检验班长', '1 小时'),
    ('7', '连续 15 点在 1σ 内', '数据分层不当或记录失真', '核查数据真实性与子组划分；重采数据', '质量工程师', '1 个班次'),
    ('8', '连续 8 点在 1σ 外', '变异异常增大（混合批次/测量系统）', '隔离；查测量系统与批次混合；复测', '质量工程师', '2 小时'),
]
start_rules = r + 1
for i, (k, rule, cause, action, owner, tlimit) in enumerate(rules, start=start_rules):
    ws.cell(row=i, column=1, value=k).alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=2, value=rule)
    ws.cell(row=i, column=3, value=cause)
    ws.cell(row=i, column=4, value=action)
    ws.cell(row=i, column=5, value=owner)
    ws.cell(row=i, column=6, value=tlimit).alignment = Alignment(horizontal='center')
box(ws, start_rules, 1, start_rules + len(rules) - 1, 6)

r = start_rules + len(rules) + 1
ws.cell(row=r, column=1, value='升级路径').font = Font(bold=True, size=12, color=NAVY)
r += 1
header(ws, r, ['级别', '触发条件', '通知对象', '时限', '联系方式', ''], [10, 40, 18, 10, 20, 8])
esc = [
    ('一级', '单点判异且原因明确', '检验班长', '15 分钟', '内线 8101'),
    ('二级', '连续判异或涉及特殊特性', '工艺工程师 + 质量工程师', '30 分钟', '内线 8202'),
    ('三级', '需停线/客户风险/批量隔离', '质量经理 + 生产经理', '1 小时', '内线 8303'),
]
for i, row in enumerate(esc, start=r + 1):
    for j, v in enumerate(row, start=1):
        ws.cell(row=i, column=j, value=v)
box(ws, r + 1, 1, r + len(esc), 5)

r = r + len(esc) + 2
ws.cell(row=r, column=1, value='恢复与放行条件').font = Font(bold=True, size=12, color=NAVY)
r += 1
rec = [
    ('恢复条件', '连续 5 组回到控制限内；原因已确认并消除；首件确认合格'),
    ('放行条件', '隔离品完成 100% 检验；不合格品按不合格品控制程序处置'),
    ('记录要求', '控制图备注 + 异常处置单 + 隔离/放行记录，保存 2 年'),
    ('再发防止', '更新 PFMEA / 控制计划 / 作业指导书（如涉及）'),
]
for i, (k, v) in enumerate(rec, start=r):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    ws.cell(row=i, column=2, value=v)
    ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=6)
    ws.cell(row=i, column=2).alignment = Alignment(wrap_text=True)
box(ws, r, 1, r + len(rec) - 1, 6)
ws.column_dimensions['D'].width = 40

# 异常记录
ws = wb.create_sheet('异常记录')
title_row(ws, 1, '异常记录（每次判异登记）', 10)
header(ws, 2, ['日期时间', '判异类型', '涉及子组/点', '可疑品处理', '原因', '措施', '恢复时间', '验证结果', '记录人', '备注'],
       [16, 10, 12, 22, 26, 26, 14, 18, 10, 20])
for i in range(3, 43):
    for c in range(1, 11):
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 42, 10)
ws.freeze_panes = 'A3'
dv_type = DataValidation(type='list', formula1='"检验1,检验2,检验3,检验4,检验5,检验6,检验7,检验8"', allow_blank=True)
ws.add_data_validation(dv_type); dv_type.add('B3:B42')

wb.save(ROOT / 'T03-控制图反应计划卡.xlsx')
print('T03 saved')

# =====================================================================
# T05 PPAP 标准包
# =====================================================================
wb = Workbook()
ws = wb.active; ws.title = '说明'
notes_sheet(ws, 'T05 PPAP 标准包 · 使用说明', [
    '',
    '用途：一份“能过审”的 PPAP 提交索引与自检包。它不替代各分文件，而是把它们组织成可检查、可追溯的包。',
    '',
    '推荐目录结构（与包内文件同放一个文件夹）：',
    '  KN-2201_PPAP_202611/',
    '  ├─ 00_索引与检查表.xlsx（本文件）',
    '  ├─ 01_设计记录/  02_工程更改/  03_客户批准/',
    '  ├─ 04_DFMEA/  05_流程图/  06_PFMEA/  07_控制计划/',
    '  ├─ 08_MSA/  09_尺寸结果/  10_材料性能/  11_初始能力/',
    '  ├─ 12_实验室/  13_AAR/  14_样品/  15_标准样件/  16_检具/',
    '  ├─ 17_客户特殊要求/  18_PSW/',
    '  └─ 附件_截图与原始数据/',
    '',
    '使用步骤：',
    '1. 「封面」填基本信息与提交等级。',
    '2. 「要素清单」逐项标状态与文件位置，自动统计完成率。',
    '3. 「能力汇总」录入各特性能力，按客户门槛自动判定。',
    '4. 「检查表」逐条自检，全部通过才可提交；未通过项须写例外与风险接受人。',
    '5. 「PSW 摘要」填声明与签字，导出打印。',
    '',
    '注意：18 项要素为 AIAG 第 4 版通用清单，实际以客户 CSR 与提交等级为准。',
])

ws = wb.create_sheet('封面')
title_row(ws, 1, 'PPAP 提交包 · 封面', 4)
header(ws, 2, ['项目', '内容', '项目', '内容'], [18, 34, 18, 34])
cover = [
    ('报告编号', 'PPAP-2026-001', '提交日期', '2026-11-25'),
    ('供应商名称', '', '供应商代码', ''),
    ('零件号', 'KN-2201', '零件名称', '转向节'),
    ('客户 / 项目', '客户A（欧系）/ 项目X', '图纸号 / 版本', 'DWG-2201 / C'),
    ('工程变更等级', 'B', '提交等级', '3'),
    ('提交原因', '初始提交', '材料 / 重量', '42CrMo / 2.35kg'),
]
r = 3
for a, b, c, d in cover:
    ws.cell(row=r, column=1, value=a).font = Font(bold=True)
    ws.cell(row=r, column=2, value=b).fill = INPUTFILL
    ws.cell(row=r, column=3, value=c).font = Font(bold=True)
    ws.cell(row=r, column=4, value=d).fill = INPUTFILL
    r += 1
box(ws, 2, 1, r - 1, 4)
dv_level = DataValidation(type='list', formula1='"1,2,3,4,5"', allow_blank=True)
ws.add_data_validation(dv_level); dv_level.add('D7')

ws = wb.create_sheet('要素清单')
title_row(ws, 1, 'PPAP 要素清单（AIAG 第 4 版，18 项）', 7)
header(ws, 2, ['#', '要素', '是否适用', '状态', '责任人', '文件位置/编号', '备注'],
       [5, 26, 12, 12, 12, 30, 24])
elements = [
    '设计记录', '工程更改文件', '客户工程批准', '设计 FMEA', '过程流程图', '过程 FMEA',
    '控制计划', '测量系统分析研究', '尺寸结果', '材料/性能试验结果', '初始过程能力研究',
    '合格实验室文件', '外观批准报告（AAR）', '生产件样品', '标准样品', '检具',
    '客户特殊要求', '零件提交保证书（PSW）'
]
for i, name in enumerate(elements, start=3):
    ws.cell(row=i, column=1, value=i - 2).alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=2, value=name)
    for c in [3, 4, 5, 6, 7]:
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 2 + len(elements), 7)

dv_apply = DataValidation(type='list', formula1='"适用,不适用"', allow_blank=True)
dv_status = DataValidation(type='list', formula1='"未开始,进行中,已完成"', allow_blank=True)
ws.add_data_validation(dv_apply); dv_apply.add(f'C3:C{2+len(elements)}')
ws.add_data_validation(dv_status); dv_status.add(f'D3:D{2+len(elements)}')

r = 4 + len(elements)
ws.cell(row=r, column=2, value='适用项数').font = Font(bold=True)
ws.cell(row=r, column=3, value=f'=COUNTIF(C3:C{2+len(elements)},"适用")').fill = CALCFILL
ws.cell(row=r + 1, column=2, value='已完成项数').font = Font(bold=True)
ws.cell(row=r + 1, column=3, value=f'=COUNTIFS(C3:C{2+len(elements)},"适用",D3:D{2+len(elements)},"已完成")').fill = CALCFILL
ws.cell(row=r + 2, column=2, value='完成率').font = Font(bold=True)
ws.cell(row=r + 2, column=3, value=f'=IF(C{r}=0,"",C{r+1}/C{r})').fill = CALCFILL
ws.cell(row=r + 2, column=3).number_format = '0%'
ws.cell(row=r + 3, column=2, value='是否全部完成').font = Font(bold=True)
ws.cell(row=r + 3, column=3, value=f'=IF(C{r}=0,"待填写",IF(C{r+1}=C{r},"是","否"))').fill = CALCFILL

ws = wb.create_sheet('能力汇总')
title_row(ws, 1, '关键特性能力汇总', 9)
header(ws, 2, ['特性', '规格', 'N', 'Cp', 'Cpk', 'Pp', 'Ppk', '门槛(Ppk)', '判定'],
       [20, 20, 8, 8, 8, 8, 8, 11, 12])
chars = [('孔径', '30.00±0.10', 125, 1.43, 1.04, 1.44, 1.05, 1.67),
         ('同轴度', '≤0.05', 125, '', 1.00, '', 0.90, 1.67)]
for i, row in enumerate(chars, start=3):
    for j, v in enumerate(row, start=1):
        c = ws.cell(row=i, column=j, value=v)
        c.fill = INPUTFILL
    ws.cell(row=i, column=9, value=f'=IF(G{i}="","",IF(G{i}>=H{i},"合格","不合格"))').fill = CALCFILL
box(ws, 2, 1, 2 + len(chars) + 3, 9)
r = 3 + len(chars) + 1
ws.cell(row=r, column=1, value='合格特性数').font = Font(bold=True)
ws.cell(row=r, column=2, value=f'=COUNTIF(I3:I{2+len(chars)},"合格")').fill = CALCFILL
ws.cell(row=r + 1, column=1, value='不合格特性数').font = Font(bold=True)
ws.cell(row=r + 1, column=2, value=f'=COUNTIF(I3:I{2+len(chars)},"不合格")').fill = CALCFILL

ws = wb.create_sheet('检查表')
title_row(ws, 1, '提交前检查表（20 项）', 6)
header(ws, 2, ['#', '检查项', '结果', '证据位置', '备注'], [5, 52, 12, 32, 24])
checks = [
    ('A 准备', '该件是否被识别为安全/法规特性（CC/SC）'),
    ('A 准备', '规格限、目标值、公差是否来自受控图纸'),
    ('A 准备', '是否明确子组大小与抽样频次'),
    ('A 准备', '数据字段是否包含 6 个追溯项'),
    ('A 准备', '是否指定分析责任人'),
    ('B 测量', '量具分辨率是否 ≤ 公差 1/10'),
    ('B 测量', '是否完成 GR&R（3 人×10 件×3 次，取件覆盖公差）'),
    ('B 测量', 'GR&R 是否 < 10%（10–30% 需书面说明）'),
    ('B 测量', '是否完成偏倚/线性（关键特性）'),
    ('B 测量', '测量方法是否与客户一致'),
    ('C 过程', '是否采集 ≥25 子组（或 300 件连续）'),
    ('C 过程', '是否做控制图并判稳'),
    ('C 过程', '不稳定项是否已识别特殊原因并处置'),
    ('C 过程', '是否计算 Cp/Cpk/Pp/Ppk'),
    ('C 过程', '是否达到客户门槛（Ppk≥1.67 / Cpk≥1.33）'),
    ('D 交付', '能力报告是否用标准模板、含结论与放行判定'),
    ('D 交付', '控制计划是否包含反应计划与停线条件'),
    ('D 交付', '是否完成 PPAP 提交前内部检查'),
    ('D 交付', '客户 CSR 要求是否逐条对照'),
    ('D 交付', '分析记录、截图、数据是否归档可追溯'),
]
for i, (g, item) in enumerate(checks, start=3):
    ws.cell(row=i, column=1, value=i - 2).alignment = Alignment(horizontal='center')
    ws.cell(row=i, column=2, value=f'[{g}] {item}')
    for c in [3, 4, 5]:
        ws.cell(row=i, column=c).fill = INPUTFILL
box(ws, 2, 1, 2 + len(checks), 5)
dv_result = DataValidation(type='list', formula1='"通过,不通过,不适用"', allow_blank=True)
ws.add_data_validation(dv_result); dv_result.add(f'C3:C{2+len(checks)}')
ws.conditional_formatting.add(f'C3:C{2+len(checks)}',
    FormulaRule(formula=['C3="不通过"'], fill=PatternFill('solid', fgColor=RED)))
ws.conditional_formatting.add(f'C3:C{2+len(checks)}',
    FormulaRule(formula=['C3="通过"'], fill=PatternFill('solid', fgColor=GREEN)))

r = 4 + len(checks)
ws.cell(row=r, column=2, value='不通过项数').font = Font(bold=True)
ws.cell(row=r, column=3, value=f'=COUNTIF(C3:C{2+len(checks)},"不通过")').fill = CALCFILL
ws.cell(row=r + 1, column=2, value='未填写项数').font = Font(bold=True)
ws.cell(row=r + 1, column=3, value=f'=COUNTBLANK(C3:C{2+len(checks)})').fill = CALCFILL
ws.cell(row=r + 2, column=2, value='提交结论').font = Font(bold=True)
ws.cell(row=r + 2, column=3, value=f'=IF(C{r+1}>0,"未完成检查",IF(C{r}=0,"可提交","存在例外：需风险接受人签字"))').fill = CALCFILL
ws.merge_cells(start_row=r + 2, start_column=3, end_row=r + 2, end_column=5)

ws = wb.create_sheet('PSW 摘要')
title_row(ws, 1, '零件提交保证书（PSW）摘要', 4)
header(ws, 2, ['项目', '内容', '项目', '内容'], [20, 34, 20, 34])
psw = [
    ('零件号', '=封面!B5', '零件名称', '=封面!D5'),
    ('图纸号 / 版本', '=封面!D6', '工程变更等级', '=封面!B7'),
    ('提交等级', '=封面!D7', '提交原因', '=封面!B8'),
    ('材料 / 重量', '=封面!D8', '供应商代码', '=封面!D4'),
]
r = 3
for a, b, c, d in psw:
    ws.cell(row=r, column=1, value=a).font = Font(bold=True)
    ws.cell(row=r, column=2, value=b).fill = CALCFILL
    ws.cell(row=r, column=3, value=c).font = Font(bold=True)
    ws.cell(row=r, column=4, value=d).fill = CALCFILL
    r += 1
r += 1
ws.cell(row=r, column=1, value='声明').font = Font(bold=True, size=12, color=NAVY)
ws.cell(row=r + 1, column=1, value='兹声明：本提交包中的样品、数据与文件符合客户图纸、规范及特殊要求；所有测量与试验结果真实有效。')
ws.merge_cells(start_row=r + 1, start_column=1, end_row=r + 3, end_column=4)
ws.cell(row=r + 1, column=1).alignment = Alignment(wrap_text=True, vertical='top')
r += 5
for i, k in enumerate(['编制 / 日期', '审核 / 日期', '批准 / 日期'], start=r):
    ws.cell(row=i, column=1, value=k).font = Font(bold=True)
    ws.cell(row=i, column=2, value='').fill = INPUTFILL
    ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=4)
box(ws, 2, 1, r + 2, 4)

wb.save(ROOT / 'T05-PPAP标准包.xlsx')
print('T05 saved')

# =====================================================================
# 示例：T03 用 KN-2201 孔径；T05 用练习包能力数据
# =====================================================================
wb = load_workbook(ROOT / 'T03-控制图反应计划卡.xlsx')
wb.save(ROOT / 'T03-控制图反应计划卡-示例.xlsx')

wb = load_workbook(ROOT / 'T05-PPAP标准包.xlsx')
ws = wb['要素清单']
done = [1, 2, 5, 6, 7, 8, 9, 11, 17, 18]
for idx, row in enumerate(range(3, 21), start=1):
    ws.cell(row=row, column=3, value='适用')
    ws.cell(row=row, column=4, value='已完成' if idx in done else '进行中')
    ws.cell(row=row, column=5, value='张工' if idx in (8, 9, 11) else '李工')
ws2 = wb['检查表']
for row in range(3, 23):
    ws2.cell(row=row, column=3, value='通过' if row not in (13, 15) else '不通过')
wb.save(ROOT / 'T05-PPAP标准包-示例.xlsx')

print('examples saved')
print('files:', sorted(p.name for p in ROOT.glob('*.xlsx')))

