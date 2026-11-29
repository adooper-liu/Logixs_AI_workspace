r"""
SupplyChainIntel · 种子灌入脚本
从 D:\Logix_supply_chain 三张种子 Excel 构建供应商主档 master/suppliers_current.csv
并初始化 intel.sqlite（suppliers 镜像表 + history 变更历史表）。

用法：
  python seed_from_xlsx.py            # 构建/重建主档与库（幂等，重复运行=重建）
  python seed_from_xlsx.py --dry      # 只打印将合并的统计，不写盘
"""
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(r"D:\Logixs_AI_workspace\projects\SupplyChainIntel")
DATA = Path(r"D:\Logix_supply_chain")
MASTER_DIR = DATA / "master"
MASTER_CSV = MASTER_DIR / "suppliers_current.csv"
DB_PATH = MASTER_DIR / "intel.sqlite"
DRY = "--dry" in sys.argv

SYS_COLS = ["工商_来源", "工商_更新日期", "业绩_来源", "业绩_更新日期", "联系_来源",
    "联系_更新日期", "最近更新"]
COLS = [
    "供应商ID", "企业名称", "层级", "大区", "产业带", "省", "市", "主打品类", "在册款数",
    "爆品款数", "爆品率%", "退货率", "爆品明细", "统一社会信用代码", "法定代表人",
    "成立日期", "注册资本万元", "实缴资本万元", "企业规模", "人员规模", "参保人数",
    "参保年份", "资质标签", "行业分类", "风险等级", "地址", "联系人", "联系人职务",
    "联系电话", "微信", "开发层级", "跟进状态", "首触日期", "寄样日期", "备注",
    *SYS_COLS,
]


def norm_name(s: str) -> str:
    """企业名称归一化：去空格、统一全半角括号、去书名号内装饰。"""
    if pd.isna(s):
        return ""
    s = str(s).replace("\n", "").replace("曾用名", " ")
    s = re.sub(r"\s+", "", s)
    return s.replace("（", "(").replace("）", ")")


def clean_multiline(s):
    """工商表企业名称列内嵌多行「曾用名」段落 → 取首行，全文存备注用。"""
    if pd.isna(s):
        return ""
    lines = [s2.strip() for s2 in str(s).splitlines() if s2.strip()]
    return lines[0] if lines else ""


def num(s):
    """从「500万元」「11.94389亿元」等文本解析万元数值。"""
    if pd.isna(s) or s == "":
        return ""
    s = str(s).strip()
    m = re.search(r"([\d.,]+)\s*亿", s)
    if m:
        return round(float(m.group(1).replace(",", "")) * 10000, 1)
    m = re.search(r"([\d.,]+)", s)
    return m.group(1).replace(",", "") if m else ""


def load_contact() -> dict:
    """1) 业绩+联系：采购联络清单 → {归一名: 字段字典}。"""
    df_lx = pd.read_excel(DATA / "采购联络清单.xlsx", dtype=str)
    df_lx.columns = [c.strip() for c in df_lx.columns]
    lx = {}
    for _, r in df_lx.iterrows():
        key = norm_name(r.get("供应商"))
        if not key:
            continue
        lx[key] = {
            "大区": r.get("大区", ""), "产业带": r.get("产业带", ""),
            "省": r.get("省", ""), "市": r.get("市", ""),
            "主打品类": r.get("主打品类", ""),
            "在册款数": r.get("产品数", ""), "爆品款数": r.get("爆品数", ""),
            "联系人": r.get("联系人", ""), "联系电话": str(r.get("联系电话", "") or ""),
        }
    return lx


def load_tier() -> tuple[dict, dict]:
    """2) 业绩补强：总表「全量爆品分层」+ 航道A/B 开发层级 → (层级表, 开发层级表)。"""
    xl = pd.ExcelFile(DATA / "供应商商机修正版总表.xlsx")
    df_fc = pd.read_excel(xl, "全量爆品分层", dtype=str, header=3)
    df_fc.columns = [str(c).strip() for c in df_fc.columns]
    tier_map, dev_tiers = {}, {}
    for _, r in df_fc.iterrows():
        key = norm_name(r.get("供应商"))
        if key:
            tier_map[key] = {
                "层级": r.get("层级", ""), "大区": r.get("大区", ""),
                "产业带": r.get("产业带", ""), "在册款数": r.get("在册款数", ""),
                "爆品款数": r.get("爆品款数", ""), "爆品率%": r.get("爆品率(%)", ""),
                "退货率": r.get("退货率", ""), "爆品明细": r.get("爆品明细", ""),
                "联系人": r.get("联系人", ""), "联系电话": str(r.get("联系电话", "") or ""),
            }
    for sheet in ("航道A_园林机械跟进", "航道B_安吉功能椅跟进"):
        df_b = pd.read_excel(xl, sheet, dtype=str, header=3)
        for _, r in df_b.iterrows():
            key = norm_name(r.get("供应商"))
            if key and pd.notna(r.get("供应商")):
                dev_tiers[key] = r.get("开发层级", "")
    return tier_map, dev_tiers


def load_bizreg() -> dict:
    """3) 工商：供应商工商信息整理「供应商主档」 → {归一名: 字段字典}。"""
    df_gs = pd.read_excel(DATA / "供应商工商信息整理.xlsx", "供应商主档", dtype=str)
    df_gs.columns = [str(c).strip() for c in df_gs.columns]
    gs = {}
    for _, r in df_gs.iterrows():
        full = r.get("企业名称")
        key = norm_name(clean_multiline(full))
        if not key:
            continue
        cancan = str(r.get("参保人数", "") or "")
        m = re.match(r"(\d+)", cancan)
        gs[key] = {
            "统一社会信用代码": r.get("信用代码", ""),
            "法定代表人": r.get("法定代表人", ""),
            "成立日期": r.get("成立日期", ""),
            "注册资本万元": num(r.get("注册资本", "")),
            "实缴资本万元": num(r.get("实缴资本", "")),
            "企业规模": r.get("企业规模", ""),
            "人员规模": r.get("人员规模", ""),
            "参保人数": m.group(1) if m else cancan,
            "参保年份": (re.search(r"(\d{4})年报", cancan) or [None, ""])[1]
            if isinstance(cancan, str) else "",
            "资质标签": r.get("企业标签", ""),
            "行业分类": r.get("行业分类", ""),
            "地址": "",  # 工商表地址粘连注册资本，主档地址优先联络清单/后续采集
        }
    return gs


def merge_rows(lx, tier_map, dev_tiers, gs) -> "pd.DataFrame":
    """4) 合并三源：按层级+爆品数排序，分配 SL-ID，拼装主档行。"""
    keys = sorted(set(lx) | set(tier_map) | set(gs))
    tier_order = {"S": 0, "A": 1, "B": 2, "C": 3}

    def sort_key(k):
        t = str(tier_map.get(k, {}).get("层级", "C"))
        tv = tier_order.get(t[:1], 9)
        try:
            hp = -int(float(tier_map.get(k, {}).get("爆品款数") or 0))
        except ValueError:
            hp = 0
        return (tv, hp, k)

    keys.sort(key=sort_key)

    today = pd.Timestamp.now().strftime("%Y-%m-%d")
    rows = []
    for i, k in enumerate(keys, 1):
        a, t, g = lx.get(k, {}), tier_map.get(k, {}), gs.get(k, {})
        row = {"供应商ID": f"SL-{i:04d}", "企业名称": k}
        for c in COLS[2:]:
            row[c] = ""
        row.update({**a, **{kk: vv for kk, vv in t.items() if vv not in ("", None)},
                    **{kk: vv for kk, vv in g.items() if vv not in ("", None)}})
        row["层级"] = t.get("层级", "")
        row["开发层级"] = dev_tiers.get(k, "")
        row["跟进状态"] = "未触达" if dev_tiers.get(k) else ""
        row["工商_来源"] = "供应商工商信息整理.xlsx" if g else ""
        row["工商_更新日期"] = today if g else ""
        row["业绩_来源"] = "采购联络清单.xlsx+总表分层" if (a or t) else ""
        row["业绩_更新日期"] = today if (a or t) else ""
        row["联系_来源"] = "采购联络清单.xlsx" if a.get("联系人") else ""
        row["联系_更新日期"] = today if a.get("联系人") else ""
        row["最近更新"] = today
        rows.append(row)
    return pd.DataFrame(rows, columns=COLS).fillna("")


def write_master(df: "pd.DataFrame") -> None:
    """5) 写主档 CSV + 重建 sqlite（镜像表 + 历史表）。"""
    MASTER_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(MASTER_CSV, index=False, encoding="utf-8-sig")

    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    cols_ddl = ", ".join(f'"{c}" TEXT' for c in COLS)
    con.execute(f'CREATE TABLE suppliers ({cols_ddl})')
    df.to_sql("suppliers", con, if_exists="append", index=False)
    con.execute("""CREATE TABLE history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT, snapshot TEXT, supplier_id TEXT, supplier_name TEXT,
        field TEXT, old TEXT, new TEXT)""")
    con.commit()
    con.close()


def main():
    lx = load_contact()
    tier_map, dev_tiers = load_tier()
    gs = load_bizreg()
    df = merge_rows(lx, tier_map, dev_tiers, gs)

    print(f"合并结果：联络 {len(lx)} + 分层 {len(tier_map)} + 工商 {len(gs)} → 主档 {len(df)} 行")
    print(f"  层级分布：{df['层级'].value_counts().to_dict()}")
    n_dev = (df['开发层级'] != '').sum()
    n_biz = (df['统一社会信用代码'] != '').sum()
    print(f"  有开发层级：{n_dev} ｜ 有工商：{n_biz}")
    if DRY:
        print("（--dry：未写盘）")
        return
    write_master(df)
    print(f"已写 {MASTER_CSV} 与 {DB_PATH}")


if __name__ == "__main__":
    main()
