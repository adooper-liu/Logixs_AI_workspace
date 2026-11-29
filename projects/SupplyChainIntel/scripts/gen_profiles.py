"""
SupplyChainIntel · 简报生成脚本
从 master/suppliers_current.csv 按模板生成一司一档简报 → profiles/

用法：
  python gen_profiles.py --tier S          # 按业绩层级批量（S/A/B/C）
  python gen_profiles.py --devtier A1      # 按开发层级（A1-A4/B1-B3）
  python gen_profiles.py --id SL-0001      # 单家
  python gen_profiles.py --all             # 全量
  python gen_profiles.py --tier S --baseline-hit 8.0   # 临时基线（默认 6.7）
"""
import argparse
import sqlite3
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(r"D:\Logixs_AI_workspace\projects\SupplyChainIntel")
DATA = Path(r"D:\Logix_supply_chain")
MASTER_CSV = DATA / "master" / "suppliers_current.csv"
DB_PATH = DATA / "master" / "intel.sqlite"
TPL = ROOT / "templates" / "一司一档简报模板.md"
PROFILES = DATA / "profiles"

FIELDS = ["供应商ID", "企业名称", "层级", "开发层级", "大区", "产业带", "省", "市",
          "主打品类", "在册款数", "爆品款数", "爆品率%", "退货率", "爆品明细",
          "联系人", "联系人职务", "联系电话", "微信",
          "统一社会信用代码", "法定代表人", "成立日期", "注册资本万元", "实缴资本万元",
          "企业规模", "人员规模", "参保人数", "参保年份", "资质标签", "行业分类",
          "风险等级", "地址", "跟进状态", "备注"]


def hist_count(con, sid):
    try:
        return con.execute("SELECT COUNT(*) FROM history WHERE supplier_id=?", (sid,)).fetchone()[0]
    except sqlite3.OperationalError:
        return 0


def profile_filename(row) -> str:
    """一司一档文件名：SL-ID_企业名（截 20 字符，斜杠与全角括号归一）。"""
    name = row['企业名称'][:20].replace('/', '_').replace('（', '(').replace('）', ')')
    return f"{row['供应商ID']}_{name}.md"


def fill(row, baseline_hit):
    ctx = {f: str(row.get(f, "") or "") for f in FIELDS}
    ctx["简报生成日期"] = date.today().isoformat()
    ctx["历史变更次数"] = "0"
    try:
        hit = float(ctx["爆品率%"] or 0)
    except ValueError:
        hit = 0
    if hit == 0:
        ctx["爆品率vs基线"] = "无爆品数据"
    elif hit >= baseline_hit:
        ctx["爆品率vs基线"] = f"高于基线 {baseline_hit}%"
    else:
        ctx["爆品率vs基线"] = f"低于基线 {baseline_hit}%"
    try:
        ret = float(ctx["退货率"] or 0)
        ctx["退货率"] = f"{ret:.2f}"
        if ret > 2.5:
            ctx["退货率"] += " ⚠️超红线2.5"
    except ValueError:
        pass
    return ctx


def render(tpl_text, ctx):
    out = tpl_text
    for k, v in ctx.items():
        out = out.replace("{{" + k + "}}", v)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier")
    ap.add_argument("--devtier")
    ap.add_argument("--id")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--baseline-hit", type=float, default=None)
    ap.add_argument("--show", action="store_true", help="打印而非写盘")
    a = ap.parse_args()

    df = pd.read_csv(MASTER_CSV, dtype=str, encoding="utf-8-sig").fillna("")
    con = sqlite3.connect(DB_PATH)
    tpl_text = TPL.read_text(encoding="utf-8")
    baseline = a.baseline_hit
    if baseline is None:
        import json
        cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
        baseline = cfg["domains"]["suppliers"]["baseline"]["hit_rate"]

    sel = df
    if a.id:
        sel = df[df["供应商ID"] == a.id]
    elif a.tier:
        sel = df[df["层级"].str.startswith(a.tier)]
    elif a.devtier:
        sel = df[df["开发层级"].str.startswith(a.devtier)]
    elif not a.all:
        ap.error("指定 --tier / --devtier / --id / --all 之一")

    if a.show:
        for _, row in sel.head(1).iterrows():
            print(render(tpl_text, fill(row, baseline)))
        return

    count = 0
    for _, row in sel.iterrows():
        tier = (row["层级"][:1] or "X").upper()
        d = PROFILES / tier
        d.mkdir(parents=True, exist_ok=True)
        path = d / profile_filename(row)
        path.write_text(render(tpl_text, fill(row, baseline)), encoding="utf-8")
        count += 1

    # 索引
    index = [
        "# 一司一档简报索引\n",
        "| ID | 企业 | 层级 | 开发层级 | 简报 | 变更次数 |",
        "|---|---|---|---|---|---|",
    ]
    for _, row in df.iterrows():
        tier = (row["层级"][:1] or "X").upper()
        p = PROFILES / tier / profile_filename(row)
        if p.exists():
            link = str(p.relative_to(PROFILES)).replace("\\", "/")
            hist = hist_count(con, row['供应商ID'])
            index.append(
                f"| {row['供应商ID']} | {row['企业名称'][:24]} | {row['层级']} "
                f"| {row['开发层级']} | [{link}]({link}) | {hist} |")
    (PROFILES / "_index.md").write_text("\n".join(index), encoding="utf-8")
    con.close()
    print(f"✅ 生成 {count} 份简报 → {PROFILES}（索引 _index.md）")


if __name__ == "__main__":
    main()
