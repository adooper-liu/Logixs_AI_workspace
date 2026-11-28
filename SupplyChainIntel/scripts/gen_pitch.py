# -*- coding: utf-8 -*-
r"""
SupplyChainIntel · 首触话术卡批量生成
从 master 主档按模板生成首触话术卡 → profiles/话术卡/

用法：
  python gen_pitch.py --group S        # S 级 7 家（业绩层级）
  python gen_pitch.py --group A1B1     # 开发层级 A1+B1（18 家）
  python gen_pitch.py --group A2B2
  python gen_pitch.py --id SL-0002     # 单家
"""
import argparse
from datetime import date
from pathlib import Path

import pandas as pd

DATA = Path(r"D:\Logix_supply_chain")
MASTER = DATA / "master" / "suppliers_current.csv"
OUT = DATA / "profiles" / "话术卡"

BASELINE_HIT = 6.7
BASELINE_RET = 1.04
# 旺季窗口（年度双季节作战图·品类节奏矩阵的粗映射；细项由人工在卡上修订）
SEASON_MAP = [
    ("儿童", "儿童用品强季节性：秋冬定样 6/30 前，主销 Q4；春夏款已过线，抓补位款"),
    ("滑梯", "儿童用品强季节性：秋冬定样 6/30 前，主销 Q4"),
    ("秋千", "儿童用品强季节性：秋冬定样 6/30 前，主销 Q4"),
    ("藤|花园|户外", "户外藤编/花园强季节性：春夏定样 9/30、下单 11/30，眼下正抢 1-3 月质检高峰产线"),
    ("遮阳|伞", "遮阳伞强季节性：供给极薄，须提前锁产能；春夏定样 9/30、下单 11/30"),
    ("割草|链锯|吹|清洗|打草", "园林机械强季节性：春夏主销，定样 9/30、下单 11/30"),
    ("按摩|可躺|办公椅|吧椅|沙龙|功能椅", "功能椅全年平稳（底仓）：可滚动小单测款，卖动再翻单，库存风险低"),
    ("沙发|床架|软体", "软体家具全年平稳（底仓）：滚动小单测款"),
    ("宠物", "宠物用品全年平稳（底仓）：滚动小单测款"),
    ("取暖|壁炉", "环境电器双波段：取暖器走秋冬，Q4 主销"),
    ("风扇|冷风|空调|除湿", "环境电器双波段：风扇/冷风扇走夏季，Q2 前定样"),
    ("厨房|小电", "厨房小电 Q4 峰：11 月备货高峰，只挑单品测款"),
]


def season_hint(catalog: str) -> str:
    for pat, tip in SEASON_MAP:
        if pd.Series([catalog]).str.contains(pat, regex=True).iloc[0]:
            return tip
    return "常规产品：全年可滚动下单，无强季节窗口"


def risk_note(level: str) -> str:
    if level == "高":
        return "评级「高」——多为关联风险（如集团关联企业），首触前核查风险构成，不构成否决"
    if level == "中":
        return "评级「中」——正常关注"
    if level == "低":
        return "评级「低」——无特别提示"
    return "待补（首轮工商采集未覆盖）"


def num_or_dash(v, fmt=None):
    try:
        f = float(v)
        return f"{f:.{fmt}f}" if fmt else str(v)
    except (ValueError, TypeError):
        return str(v) or "—"


def make_card(row) -> str:
    hit = num_or_dash(row["爆品率%"], 1)
    ret = num_or_dash(row["退货率"], 2)
    over = "，⚠️超红线 2.5" if (ret != "—" and float(ret) > 2.5) else ""  # noqa
    highlights = []
    try:
        if float(row["爆品率%"]) >= BASELINE_HIT:
            highlights.append(f"爆品率 {hit}% 高于基线 {BASELINE_HIT}%")
        elif float(row["爆品款数"] or 0) >= 3:
            highlights.append(f"{row['爆品款数']} 个爆品款（基线爆品率 {BASELINE_HIT}%）")
    except (ValueError, TypeError):
        pass
    try:
        if float(row["退货率"]) < BASELINE_RET:
            highlights.append(f"退货率 {ret} 优于大盘 {BASELINE_RET}{over}")
    except (ValueError, TypeError):
        pass
    detail = row["爆品明细"] or row["主打品类"]
    first_items = "、".join(str(detail).split("、")[:2]) if detail else row["主打品类"]
    contacts = str(row["联系电话"]).replace("，", " / ")
    return f"""# 首触话术卡 · {row['企业名称']}（{row['供应商ID']}）

- 层级 {row['层级'] or '—'}/{row['开发层级'] or '—'}｜{row['产业带'] or row['大区']}｜风险{row['风险等级'] or '待补'}
- 联系人：{row['联系人'] or '待补'} {contacts}
- 开场用爆品：{first_items or '待补'}；数据亮点：{"；".join(highlights) or "无爆品数据，以品类产能为切入点"}
- 切入品类：{row['主打品类'] or '待补'}｜旺季窗口：{season_hint(row['主打品类'])}
- 风险提示：{risk_note(row['风险等级'])}
- 下一步承诺：☐ 加微信发资料 ☐ 约电话 ☐ 寄样 ｜ 日期：____

> 电话开场（见 templates/首触话术模板.md ①）与微信文案（②）按模板现场套用；
> 联系完成后在主档「跟进域」记 跟进状态/首触日期/备注。
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group"); ap.add_argument("--id")
    a = ap.parse_args()

    df = pd.read_csv(MASTER, dtype=str, encoding="utf-8-sig").fillna("")
    if a.id:
        sel = df[df["供应商ID"] == a.id]
        tag = a.id
    elif a.group == "S":
        sel = df[df["层级"].str.startswith("S")]
        tag = "S级"
    elif a.group == "A1B1":
        sel = df[df["开发层级"].str.startswith(("A1", "B1"))]
        tag = "A1B1"
    elif a.group == "A2B2":
        sel = df[df["开发层级"].str.startswith(("A2", "B2"))]
        tag = "A2B2"
    else:
        ap.error("指定 --group S|A1B1|A2B2 或 --id")

    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    for _, row in sel.iterrows():
        p = OUT / f"{row['供应商ID']}_{row['企业名称'][:20].replace('/', '_')}.md"
        p.write_text(make_card(row), encoding="utf-8")
        n += 1
    print(f"✅ 生成 {n} 张话术卡（{tag}）→ {OUT} ｜ {date.today()}")


if __name__ == "__main__":
    main()
