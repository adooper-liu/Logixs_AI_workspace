# 生成项目跟踪表（xlsx）
import subprocess, sys
try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'openpyxl'])
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

from pathlib import Path
from datetime import date

OUT = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\跟踪\项目跟踪表.xlsx')
OUT.parent.mkdir(parents=True, exist_ok=True)

head_fill = PatternFill('solid', fgColor='1F4E79')
head_font = Font(color='FFFFFF', bold=True, size=11)
thin = Side(style='thin', color='BFBFBF')
border = Border(left=thin, right=thin, top=thin, bottom=thin)

wb = Workbook()

def sheet(name, headers, rows, widths):
    ws = wb.create_sheet(name)
    ws.append(headers)
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill = head_fill; cell.font = head_font
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = border
        ws.column_dimensions[get_column_letter(c)].width = widths[c - 1]
    for r in rows:
        ws.append(r)
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(headers)):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(vertical='top', wrap_text=True)
    ws.freeze_panes = 'A2'
    ws.row_dimensions[1].height = 30
    return ws

# 1 里程碑
milestones = [
    [1, '项目启动会、学员确定', '项目经理', '12-01', '未开始', ''],
    [4, 'M1 完成 + 3 个件 GR&R', '讲师A', '12-15', '未开始', 'Gate1：≥2 件 GR&R<30%'],
    [6, 'M2 完成 + 控制图上墙', '讲师A', '12-29', '未开始', 'Gate2：有反应计划'],
    [8, 'M3 完成 + 基线能力报告', '讲师A', '01-12', '未开始', 'Gate3：目标锁定'],
    [10, 'M4 完成 + 改善实施', '讲师B', '01-26', '未开始', 'Gate4：Cpk 可测提升'],
    [12, '试点验收 + 模板 v1.0', '项目经理', '02-09', '未开始', 'Gate5：Cpk≥1.33、PPM-50%'],
    [16, '第一个复制件启动', '质量经理', '03-09', '未开始', '20 项检查表通过'],
    [24, '3 个件复制完成', '质量经理', '04-20', '未开始', '模板覆盖≥60%'],
    [36, '机制运行 + 年度复盘', '发起人', '06-01', '未开始', '纳入 KPI/内审'],
]
sheet('里程碑', ['周次', '事项', '责任人', '计划日期', '状态', 'Gate 标准'], milestones,
      [8, 40, 14, 12, 10, 34])

# 2 课程进度
courses = [
    ['M0', 'APQP 前置说明', 2, '质量经理', '', 0, '✅ 三件套'],
    ['M1', '数据与测量系统（4+1 选学）', 5, '讲师A', '', 0, '✅ 三件套'],
    ['M2', '过程稳定性（含计数型图）', 4, '讲师A', '', 0, '✅ 三件套'],
    ['M3', '过程能力', 4, '讲师A', '', 0, '✅ 三件套'],
    ['M4', '根因分析', 6, '讲师B', '', 0, '✅ 三件套'],
    ['M5', '实验设计 DOE', 8, '讲师B', '', 0, '✅ 三件套'],
    ['M6', 'PPAP 与客户沟通', 4, '讲师A', '', 0, '✅ 三件套'],
    ['M7', '策划与设计风险', 4, '质量经理', '', 0, '✅ 三件套'],
    ['M8', '过程设计与控制计划', 4, '工艺', '', 0, '✅ 三件套'],
    ['M9', '量产爬坡与持续改进', 4, '质量经理', '', 0, '✅ 三件套'],
]
sheet('课程进度', ['模块', '主题', '课时', '讲师', '计划日期', '完成率%', '资产状态'], courses,
      [8, 24, 8, 10, 12, 10, 30])

# 3 学员成绩
students = [
    ['（示例）张三', '质量工程师', 0, 0, 0, 0, 0, 0, 0, '待授权'],
    ['（示例）李四', '工艺工程师', 0, 0, 0, 0, 0, 0, 0, '待授权'],
    ['（示例）王五', '检验班长', 0, 0, 0, 0, 0, 0, 0, '待授权'],
]
sheet('学员成绩', ['姓名', '角色', 'M1', 'M2', 'M3', 'M4', 'M5', 'M6', '总分', '授权状态'], students,
      [14, 14, 8, 8, 8, 8, 8, 8, 8, 12])

# 4 试点指标
indicators = [
    ['孔径 Cpk', 1.04, '≥1.33', '', '2026-12-01', '质量工程师', ''],
    ['孔径 Ppk', 1.05, '≥1.33', '', '2026-12-01', '质量工程师', ''],
    ['同轴度 Ppk', 0.90, '≥1.33', '', '2026-12-01', '质量工程师', ''],
    ['孔径 GR&R %', 33.6, '<10', '', '2026-12-01', '质量工程师', ''],
    ['客户端 PPM', 12500, '≤6000', '', '2026-12-01', '质量经理', ''],
    ['控制图运行周数', 0, '≥4', '', '2026-12-01', '检验班长', ''],
]
sheet('试点指标', ['指标', '基线', '目标', '当前', '更新日期', '责任人', '备注'], indicators,
      [18, 10, 12, 10, 14, 14, 24])

# 5 模板清单
templates = [
    ['T01', '数据采集表（含追溯字段）', '质量', '已完成', '推广/模板/T01-数据采集表.xlsx'],
    ['T02', 'MSA 报告模板', '质量', '已完成', '推广/模板/T02-MSA报告.xlsx'],
    ['T03', '控制图反应计划', '工艺', '已完成', '推广/模板/T03-控制图反应计划卡.xlsx'],
    ['T04', '能力报告模板（PPAP 用）', '质量', '已完成', '推广/模板/T04-能力报告.xlsx'],
    ['T05', 'PPAP 标准包', '质量', '已完成', '推广/模板/T05-PPAP标准包.xlsx'],
    ['T06', '8D 证据链模板', '质量', '已完成', '推广/模板/T06-8D证据链.xlsx'],
    ['T07', '客户 CSR 矩阵', '质量经理', '已完成', '推广/模板/T07-客户CSR矩阵.xlsx'],
    ['T08', '4M 变更通知模板', '工艺', '已完成', '推广/模板/T08-4M变更通知.xlsx'],
    ['T09', '供应商能力协议', 'SQA', '已完成', '推广/模板/T09-供应商能力协议.xlsx'],
    ['T10', '培训与资格记录', 'HR/质量', '已完成', '推广/模板/T10-培训与资格记录.xlsx'],
    ['T11', '质量看板（周更）', '质量', '已完成', '推广/模板/T11-质量看板.xlsx'],
    ['T12', '项目复盘模板', '项目经理', '已完成', '推广/模板/T12-项目复盘.xlsx'],
    ['T13', '特殊特性清单', '质量', '已完成', '推广/模板/T13-特殊特性清单.xlsx'],
    ['T14', 'DFMEA/PFMEA 表', '质量', '已完成', '推广/模板/T14-FMEA.xlsx'],
    ['T15', '控制计划', '工艺', '已完成', '推广/模板/T15-控制计划.xlsx'],
    ['T16', '过程流程图', '工艺', '已完成', '推广/模板/T16-过程流程图.xlsx'],
]
sheet('模板清单', ['编号', '模板', '责任', '状态', '位置'], templates,
      [8, 32, 12, 10, 34])

# 6 风险
risks = [
    ['学员生产任务冲突', '高', '中', '课程安排淡季；每次 2h 而非半天', '项目经理'],
    ['讲师能力不足', '中', '中', '先用练习包试讲，项目经理旁听', '质量经理'],
    ['试点件选错/无收益', '中', '高', '按 PPM 高+数据可得+客户压力三条选', '质量经理'],
    ['改善无效', '中', '高', 'Gate3 重估，必要时换件', '项目经理'],
    ['推广阻力', '高', '中', '先做 1 个复制件样板', '质量经理'],
    ['客户不认新数据', '低', '高', '提前与 SQE 对齐测量与抽样', 'SQE 对接人'],
]
sheet('风险', ['风险', '概率', '影响', '应对', '责任人'], risks,
      [28, 8, 8, 44, 14])

# 删除默认 sheet
if 'Sheet' in wb.sheetnames:
    del wb['Sheet']

wb.save(OUT)
print('saved:', OUT)
print('sheets:', wb.sheetnames)







