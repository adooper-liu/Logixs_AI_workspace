# 生成汽车零部件供应商练习数据（模拟真实问题）
# 输出：data/*.csv + answer_key.json
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(20261125)
ROOT = Path(r'D:\Logixs_AI_workspace\projects\Minitab教学项目\练习包')
DATA = ROOT / 'data'
DATA.mkdir(parents=True, exist_ok=True)

TOL = 0.20              # 孔径公差 30.00 ±0.10
LSL, USL = 29.90, 30.10
USL_COAX = 0.05         # 同轴度上限

# ---------------------------------------------------------------- 1) 能力数据 25 子组 × 5
rows = []
for sg in range(1, 26):
    machine = [1, 2, 3][(sg - 1) % 3]          # 机台轮换
    shift = 1 if sg <= 12 else 2
    mat = ((sg - 1) // 5) % 5 + 1
    for j in range(5):
        part_no = (sg - 1) * 5 + j + 1
        # 孔径：中心偏移 +0.028，M3 在第 16 子组后漂移 +0.012（制造一个特殊原因）
        drift = 0.012 if (machine == 3 and sg >= 16) else 0.0
        bore = 30.000 + 0.028 + drift + rng.normal(0, 0.022) + rng.normal(0, 0.006)
        # 同轴度：均值 0.026，M2 在第 13 子组后恶化 +0.010
        coax = max(0.005, rng.normal(0.026, 0.008))
        if machine == 2 and sg >= 13:
            coax += 0.010
        rows.append(dict(子组=sg, 件号=part_no, 机台=machine, 班次=shift,
                         材料批=mat, 孔径=round(bore, 3), 同轴度=round(coax, 4)))
df = df_cap = pd.DataFrame(rows)
df_cap.to_csv(DATA / 'CTQ_25x5_转向节.csv', index=False, encoding='utf-8-sig')

# ---------------------------------------------------------------- 2) GR&R 3人×10件×3次
parts_target = np.linspace(29.905, 30.095, 10)      # 取件覆盖公差
op_bias = {1: 0.0, 2: 0.010, 3: -0.006}
grr = []
for pidx, target in enumerate(parts_target, start=1):
    for op in (1, 2, 3):
        for trial in (1, 2, 3):
            y = target + op_bias[op] + rng.normal(0, 0.010)
            grr.append(dict(零件=pidx, 操作员=op, 试验=trial, 测量值=round(y, 3)))
df_grr = pd.DataFrame(grr)
df_grr.to_csv(DATA / 'GRR_孔径_3x10x3.csv', index=False, encoding='utf-8-sig')

# ---------------------------------------------------------------- 3) 出货检验 1200 件（PPM 基线）
n_ship = 1200
ship_defects = []
for i in range(1, n_ship + 1):
    bore = 30.000 + 0.028 + rng.normal(0, 0.026)
    coax = max(0.005, rng.normal(0.027, 0.009))
    bad = []
    if bore < LSL: bad.append('孔径偏小')
    if bore > USL: bad.append('孔径偏大')
    if coax > USL_COAX: bad.append('同轴度超差')
    ship_defects.append(dict(件号=i, 孔径=round(bore, 3), 同轴度=round(coax, 4),
                             判定='NG' if bad else 'OK', 缺陷=','.join(bad)))
df_ship = pd.DataFrame(ship_defects)
df_ship.to_csv(DATA / '出货检验_1200件.csv', index=False, encoding='utf-8-sig')

# ---------------------------------------------------------------- 4) 客诉台账（伪基线素材）
claims = pd.DataFrame([
    dict(日期='2026-03-12', 客户='客户A(欧系)', 件号='KN-2201', 缺陷='孔径超上限', 数量=46, 索赔金额=18200, 状态='已关闭'),
    dict(日期='2026-05-08', 客户='客户B(美系)', 件号='KN-2201', 缺陷='同轴度超差', 数量=120, 索赔金额=47500, 状态='8D进行中'),
    dict(日期='2026-06-21', 客户='客户D(日系)', 件号='BR-1108', 缺陷='装配干涉', 数量=18, 索赔金额=9600, 状态='已关闭'),
    dict(日期='2026-08-02', 客户='客户F(新能源)', 件号='KN-2305', 缺陷='同轴度超差', 数量=260, 索赔金额=88000, 状态='8D进行中'),
    dict(日期='2026-09-15', 客户='客户C(美系)', 件号='KN-2201', 缺陷='孔径偏小', 数量=33, 索赔金额=12400, 状态='已关闭'),
])
claims.to_csv(DATA / '客诉台账.csv', index=False, encoding='utf-8-sig')

# ---------------------------------------------------------------- 5) 计算期望结果（答案 key）
def cpk(x, lsl=None, usl=None):
    x = np.asarray(x, dtype=float)
    mu, sd = x.mean(), x.std(ddof=1)
    vals = []
    if usl is not None: vals.append((usl - mu) / (3 * sd))
    if lsl is not None: vals.append((mu - lsl) / (3 * sd))
    return mu, sd, min(vals), (None if lsl is None or usl is None else (usl - lsl) / (6 * sd))

def capa_within(d, col, lsl=None, usl=None):
    """按 Minitab 口径：Cp/Cpk 用组内合并标准差，Pp/Ppk 用整体标准差"""
    x = d[col].astype(float)
    mu = x.mean()
    sd_overall = x.std(ddof=1)
    pooled_var = d.groupby('子组')[col].var(ddof=1).mean()   # 等样本量时 = 合并方差
    sd_within = math.sqrt(pooled_var)
    cp = cpk_within = pp = ppk = None
    if lsl is not None and usl is not None:
        cp = (usl - lsl) / (6 * sd_within)
        pp = (usl - lsl) / (6 * sd_overall)
    cand_w, cand_o = [], []
    if usl is not None:
        cand_w.append((usl - mu) / (3 * sd_within)); cand_o.append((usl - mu) / (3 * sd_overall))
    if lsl is not None:
        cand_w.append((mu - lsl) / (3 * sd_within)); cand_o.append((mu - lsl) / (3 * sd_overall))
    cpk_within, ppk = min(cand_w), min(cand_o)
    return dict(mean=mu, sd_overall=sd_overall, sd_within=sd_within,
                cp=cp, cpk=cpk_within, pp=pp, ppk=ppk)

b = capa_within(df_cap, '孔径', LSL, USL)
c = capa_within(df_cap, '同轴度', None, USL_COAX)

# GR&R（交叉 ANOVA 法）
def grr_anova(d):
    parts = sorted(d['零件'].unique()); ops = sorted(d['操作员'].unique())
    r = d.groupby(['零件', '操作员']).size().iloc[0]
    p, o = len(parts), len(ops)
    grand = d['测量值'].mean()
    part_mean = d.groupby('零件')['测量值'].mean()
    oper_mean = d.groupby('操作员')['测量值'].mean()
    cell_mean = d.groupby(['零件', '操作员'])['测量值'].mean()
    ss_part = r * o * ((part_mean - grand) ** 2).sum()
    ss_oper = r * p * ((oper_mean - grand) ** 2).sum()
    ss_int = r * sum((cell_mean[(pi, oi)] - part_mean[pi] - oper_mean[oi] + grand) ** 2
                     for pi in parts for oi in ops)
    ss_err = sum((row['测量值'] - cell_mean[(row['零件'], row['操作员'])]) ** 2
                 for _, row in d.iterrows())
    ms_err = ss_err / (p * o * (r - 1))
    ms_int = ss_int / ((p - 1) * (o - 1))
    ms_oper = ss_oper / (o - 1)
    ms_part = ss_part / (p - 1)
    var_rep = ms_err
    var_int = max(0.0, (ms_int - ms_err) / r)
    var_oper = max(0.0, (ms_oper - ms_int) / (r * p))
    var_grr = var_rep + var_int + var_oper
    var_part = max(0.0, (ms_part - ms_int) / (r * o))
    tv = var_grr + var_part
    return dict(repeatability_sd=math.sqrt(var_rep), reproducibility_sd=math.sqrt(var_oper + var_int),
                grr_sd=math.sqrt(var_grr), part_sd=math.sqrt(var_part), total_sd=math.sqrt(tv),
                pct_grr_tolerance=600 * math.sqrt(var_grr) / TOL,
                pct_grr_tv=100 * math.sqrt(var_grr) / math.sqrt(tv),
                ndc=1.41 * (math.sqrt(var_part) / math.sqrt(var_grr)) if var_grr > 0 else None)

g = grr_anova(df_grr)
ng_count = int((df_ship['判定'] == 'NG').sum())
ppm = ng_count / n_ship * 1e6

answer = dict(
    孔径=dict(mean=round(b['mean'], 4), sd_within=round(b['sd_within'], 4), sd_overall=round(b['sd_overall'], 4),
            cp=round(b['cp'], 2), cpk=round(b['cpk'], 2), pp=round(b['pp'], 2), ppk=round(b['ppk'], 2),
            below_lsl=int((df_cap['孔径'] < LSL).sum()), above_usl=int((df_cap['孔径'] > USL).sum())),
    同轴度=dict(mean=round(c['mean'], 4), sd_within=round(c['sd_within'], 4), sd_overall=round(c['sd_overall'], 4),
             cpk=round(c['cpk'], 2), ppk=round(c['ppk'], 2), over_usl=int((df_cap['同轴度'] > USL_COAX).sum())),
    grr=dict(grr_sd=round(g['grr_sd'], 4), pct_grr_tolerance=round(g['pct_grr_tolerance'], 1),
             pct_grr_tv=round(g['pct_grr_tv'], 1), ndc=round(g['ndc'], 1) if g['ndc'] else None,
             repeatability_sd=round(g['repeatability_sd'], 4),
             reproducibility_sd=round(g['reproducibility_sd'], 4)),
    出货检验=dict(n=n_ship, ng=ng_count, ppm=round(ppm)),
)
(ROOT / 'answer_key.json').write_text(json.dumps(answer, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(answer, ensure_ascii=False, indent=2))
print('files:', [p.name for p in DATA.glob('*.csv')])

