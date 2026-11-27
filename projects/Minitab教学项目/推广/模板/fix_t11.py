# 修正 T11 看板 KPI 取数公式（列引用）
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from pathlib import Path

b = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板')
pos = [(4, 1, 3), (4, 4, 4), (4, 7, 5), (9, 1, 6), (9, 4, 7), (9, 7, 8)]

for name in ['T11-质量看板.xlsx', 'T11-质量看板-示例.xlsx']:
    f = b / name
    wb = load_workbook(f)
    ws = wb['看板']
    for r, c, col in pos:
        L = get_column_letter(col)
        formula = '=IFERROR(LOOKUP(9E+307,数据录入!{0}:{0}),"待录入")'.format(L)
        ws.cell(row=r + 1, column=c, value=formula)
    wb.save(f)
    print('fixed', name)

ws = load_workbook(b / 'T11-质量看板.xlsx')['看板']
for cell in ['A5', 'D5', 'G5', 'A10', 'D10', 'G10']:
    print(cell, ws[cell].value)

