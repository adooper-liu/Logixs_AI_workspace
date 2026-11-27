# 用练习包数据填充三份模板，生成“示例”版本，并核算预期值
import pandas as pd, math
from openpyxl import load_workbook
from pathlib import Path

ROOT = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\推广\模板')
DATA = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\练习包\data')

cap = pd.read_csv(DATA / 'CTQ_25x5_转向节.csv')
grr = pd.read_csv(DATA / 'GRR_孔径_3x10x3.csv')

# ---------------- T01 示例
wb = load_workbook(ROOT / 'T01-数据采集表.xlsx')
ws = wb['设置']
for cell, val in {'B3': 'KN-2201', 'B4': '转向节', 'B5': '主销孔孔径', 'B6': 'mm',
                  'B7': 30.0, 'B8': 29.9, 'B9': 30.1, 'B10': '客户A（欧系）',
                  'B11': '2026-09-01 至 2026-09-30', 'B12': '张工', 'B13': '李工'}.items():
    ws[cell] = val

ws = wb['采集表']
for i, row in cap.iterrows():
    r = 3 + i
    ws.cell(row=r, column=2, value=f'2026-09-{(i % 28) + 1:02d} 08:00')
    ws.cell(row=r, column=3, value=f'KN{int(row["件号"]):04d}')
    ws.cell(row=r, column=4, value=f'机台{int(row["机台"])}')
    ws.cell(row=r, column=5, value='早班' if int(row['班次']) == 1 else '夜班')
    ws.cell(row=r, column=6, value=f'L{int(row["材料批"])}')
    ws.cell(row=r, column=7, value=f'OP{(int(row["机台"]) % 3) + 1}')
    ws.cell(row=r, column=8, value=int(row['子组']))
    ws.cell(row=r, column=9, value=float(row['孔径']))
wb.save(ROOT / 'T01-数据采集表-示例.xlsx')

# ---------------- T02 示例
wb = load_workbook(ROOT / 'T02-MSA报告.xlsx')
ws = wb['数据']
for i, row in grr.iterrows():
    r = 3 + i
    ws.cell(row=r, column=2, value=int(row['零件']))
    ws.cell(row=r, column=3, value=int(row['操作员']))
    ws.cell(row=r, column=4, value=int(row['试验']))
    ws.cell(row=r, column=5, value=float(row['测量值']))
ws = wb['结果']
ws['B3'] = 0.2
ws['B4'] = 33.57
ws['B5'] = 30.93
ws['B6'] = 13.05
ws['B7'] = 8
ws['B8'] = 0.706
ws = wb['报告']
for cell, val in {'B3': 'MSA-20260915-001', 'B4': 'KN-2201 / 转向节', 'B5': '孔径 / 数显卡尺',
                  'B6': 'G-001 / 0.001mm', 'B7': '客户A（欧系）/ 项目X', 'B8': '2026-09-15 / 张工',
                  'B9': '恒温 20±2℃，早班'}.items():
    ws[cell] = val
wb.save(ROOT / 'T02-MSA报告-示例.xlsx')

# ---------------- T04 示例
wb = load_workbook(ROOT / 'T04-能力报告.xlsx')
ws = wb['设置']
for cell, val in {'B3': 'KN-2201', 'B4': '转向节', 'B5': '主销孔孔径', 'B6': 'mm', 'B7': 30.0,
                  'B8': 29.9, 'B9': 30.1, 'B10': 5, 'B11': 2.326, 'B12': '客户A（欧系）',
                  'B13': '初始（PPAP）'}.items():
    ws[cell] = val

ws = wb['数据']
for sg, g in cap.groupby('子组'):
    r = 2 + int(sg)
    for j, v in enumerate(sorted(g['孔径'].tolist())[:5]):
        ws.cell(row=r, column=2 + j, value=float(v))
wb.save(ROOT / 'T04-能力报告-示例.xlsx')

# ---------------- 核算预期值（Python 复算，核对 Excel 公式口径）
vals = cap['孔径'].astype(float).values
mean = vals.mean(); sd_all = vals.std(ddof=1)
rbar = cap.groupby('子组')['孔径'].apply(lambda s: s.max() - s.min()).mean()
d2 = 2.326
sd_within = rbar / d2
cp = (30.1 - 29.9) / (6 * sd_within)
cpk = min((30.1 - mean) / (3 * sd_within), (mean - 29.9) / (3 * sd_within))
pp = (30.1 - 29.9) / (6 * sd_all)
ppk = min((30.1 - mean) / (3 * sd_all), (mean - 29.9) / (3 * sd_all))
print(f'预期：均值={mean:.4f} Rbar={rbar:.5f} σ组内={sd_within:.5f} σ整体={sd_all:.5f}')
print(f'预期：Cp={cp:.2f} Cpk={cpk:.2f} Pp={pp:.2f} Ppk={ppk:.2f}')
print('（Excel 打开 T04-能力报告-示例.xlsx 的「计算」页应与上表一致）')

