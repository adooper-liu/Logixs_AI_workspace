r"""
SupplyChainIntel · Buyer 域种子灌入
从 Buyer 四件套构建客户主档 master/buyers_current.csv + buyers_intel.sqlite。

主键：客户ID（沿用修复版主档的稳定 ID）。分类明细按公司名称 fuzzy 对齐（无 ID），
寄样统计按收件单位/收件地址聚合，只回填匹配到的客户。

用法：
  python seed_buyers.py            # 构建主档（幂等重建）
  python seed_buyers.py --dry      # 只打印统计
"""
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(r"D:\Logixs_AI_workspace\projects\SupplyChainIntel")
DATA = Path(r"D:\Logix_supply_chain")
MASTER_DIR = DATA / "master"
MASTER_CSV = MASTER_DIR / "buyers_current.csv"
DB_PATH = MASTER_DIR / "buyers_intel.sqlite"
DRY = "--dry" in sys.argv

SYS_COLS = ["联系_来源", "联系_更新日期", "分类_来源", "分类_更新日期", "备注_来源",
    "备注_更新日期", "寄样_来源", "寄样_更新日期", "最近更新"]
COLS = [
    "客户ID", "公司名称", "联系人", "电话主号", "电话全部", "手机", "传真", "地址",
    "业务员", "协同业务员", "客户类型", "产品线", "需求标签", "对接最终客户", "状态",
    "备注", "最近寄样日期", "寄样次数", *SYS_COLS,
]


def norm(s):
    if pd.isna(s):
        return ""
    s = re.sub(r"\s+", "", str(s).replace("\n", " "))
    return s.replace("（", "(").replace("）", ")")


def load_skeleton() -> "pd.DataFrame":
    """1) 主档骨架：修复版（16,781 行，含清洗后电话/地址/业务员）。"""
    fx = pd.read_excel(DATA / "Buyer客户主档_修复版.xlsx", "客户主档_修复版", dtype=str)
    df = pd.DataFrame(index=fx.index, columns=COLS)
    df["客户ID"] = fx["客户ID"]
    df["公司名称"] = fx["公司"].fillna("")
    df["联系人"] = fx["联系人"].fillna("")
    df["电话主号"] = fx["电话(主号)"].fillna("")
    df["电话全部"] = fx["电话(全部)"].fillna("")
    df["地址"] = fx["地址"].fillna("")
    df["业务员"] = fx["业务员"].fillna("")
    df["备注"] = fx["备注"].fillna("")
    return df


def merge_extra(df: "pd.DataFrame") -> None:
    """2) 整理版补充：手机/传真/需求标签/状态/协同业务员（同客户ID优先，公司名兜底）。"""
    t = pd.read_excel(DATA / "Buyer客户主档_整理版.xlsx", "客户主档", dtype=str)
    t = t[t["客户ID"] != "FClientID"]  # 剔除字段名行
    t["公司名称"] = t["公司名称"].fillna("")
    # 建索引：客户ID -> 主档行号；公司名归一化 -> 主档行号
    cid_idx = {}
    for i, cid in zip(df.index, df["客户ID"], strict=False):
        cid_idx.setdefault(str(cid), i)
    name_idx = {}
    for i, n in zip(df.index, df["公司名称"], strict=False):
        if n:
            name_idx.setdefault(norm(n), i)

    for _, r in t.iterrows():
        i = cid_idx.get(str(r["客户ID"]))
        if i is None:
            i = name_idx.get(norm(r["公司名称"]))
        if i is None:
            continue
        for src, dst in [("手机", "手机"), ("传真", "传真"), ("需求标签", "需求标签"),
                         ("状态", "状态"), ("协同业务员", "协同业务员"), ("地址", "地址")]:
            v = r.get(src)
            cur = str(df.at[i, dst]).strip()
            if pd.notna(v) and str(v).strip() and (pd.isna(df.at[i, dst]) or not cur):
                df.at[i, dst] = str(v).strip()


def merge_classification(df: "pd.DataFrame") -> int:
    """3) 分类明细：客户类型/产品线/对接最终客户（按公司名匹配，907 家）。返回匹配数。"""
    c = pd.read_excel(DATA / "Buyer客户分类画像_整理版.xlsx", "分类客户明细", dtype=str)
    c = c[c["公司名称"].fillna("") != "总计"]
    c_idx = {}
    for _, r in c.iterrows():
        c_idx.setdefault(norm(r["公司名称"]), r)
    matched_cls = 0
    for i in df.index:
        key = norm(df.at[i, "公司名称"])
        if key and key in c_idx:
            r = c_idx[key]
            df.at[i, "客户类型"] = r.get("客户类型", "") or ""
            df.at[i, "产品线"] = r.get("产品线", "") or ""
            df.at[i, "对接最终客户"] = r.get("对接最终客户", "") or ""
            matched_cls += 1
    return matched_cls


def merge_samples(df: "pd.DataFrame") -> int:
    """4) 寄样统计：收件明细按收件单位聚合（名称互含匹配）。返回匹配数。"""
    a = pd.read_excel(DATA / "Buyer收件地址库_整理版.xlsx", "收件明细", dtype=str)
    a["收件单位"] = a["收件单位"].fillna("")
    agg = a.groupby("收件单位").agg(寄样次数=("记录ID", "count"),
                                    最近寄样=("记录ID", "max"))
    agg_norm = {norm(k): (k, agg.at[k, "寄样次数"], agg.at[k, "最近寄样"]) for k in agg.index if k}
    matched_snd = 0
    for i in df.index:
        key = norm(df.at[i, "公司名称"])
        if not key:
            continue
        hit = None
        if key in agg_norm:
            hit = agg_norm[key]
        else:
            # 收件单位与公司名互含（别名/简称，如「萌恒」对「宁波萌恒…公司」）
            for nk, v in agg_norm.items():
                if not nk:
                    continue
                if len(key) >= 4 and (key in nk or nk in key):
                    hit = v
                    break
        if hit:
            df.at[i, "寄样次数"] = str(hit[1])
            df.at[i, "最近寄样日期"] = str(hit[2])
            matched_snd += 1
    return matched_snd


def stamp_sources(df: "pd.DataFrame") -> None:
    """5) 盖来源与更新日期列。"""
    today = pd.Timestamp.now().strftime("%Y-%m-%d")
    df["联系_来源"] = "Buyer客户主档_修复版+整理版"
    df["联系_更新日期"] = today
    df["备注_来源"] = "Buyer客户主档_修复版"
    df["备注_更新日期"] = today
    df["分类_来源"] = "Buyer客户分类画像_整理版"
    df["分类_更新日期"] = today
    df["寄样_来源"] = "Buyer收件地址库_整理版"
    df["寄样_更新日期"] = today
    df["最近更新"] = today
    df.fillna("", inplace=True)


def write_master(df: "pd.DataFrame") -> None:
    """6) 写主档 CSV + 重建 sqlite（buyers 镜像表 + history）。"""
    MASTER_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(MASTER_CSV, index=False, encoding="utf-8-sig")
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    cols_ddl = ", ".join(f'"{c}" TEXT' for c in COLS)
    con.execute(f"CREATE TABLE buyers ({cols_ddl})")
    df.to_sql("buyers", con, if_exists="append", index=False)
    con.execute("""CREATE TABLE history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT, snapshot TEXT, customer_id TEXT, customer_name TEXT,
        field TEXT, old TEXT, new TEXT)""")
    con.commit()
    con.close()


def main():
    df = load_skeleton()
    merge_extra(df)
    matched_cls = merge_classification(df)
    matched_snd = merge_samples(df)
    stamp_sources(df)

    print(f"Buyer 主档 {len(df)} 行 ｜ 分类匹配 {matched_cls} ｜ 寄样匹配 {matched_snd}")
    print(f"  状态分布：{df['状态'].value_counts().head(6).to_dict()}")
    print(f"  客户类型TOP：{df['客户类型'].value_counts().head(5).to_dict()}")
    if DRY:
        print("（--dry：未写盘）")
        return
    write_master(df)
    print(f"已写 {MASTER_CSV} 与 {DB_PATH}")


if __name__ == "__main__":
    main()
