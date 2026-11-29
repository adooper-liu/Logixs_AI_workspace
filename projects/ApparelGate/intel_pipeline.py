r"""
元宝情报流水线 · 结构化入库器
用法：
  python intel_pipeline.py add 条目.json          # 单条入库（Claude 从粘贴文本提取后生成）
  python intel_pipeline.py import 批量.json       # 多条入库（数组）
  python intel_pipeline.py stats                  # 库统计
  python intel_pipeline.py list --company 晶苑    # 按企业查条目
库：D:\Logix_apparel\intel_yuanbao.csv（UTF-8-SIG，Excel 可直接开）
"""
import csv
import json
import sys
from datetime import date
from pathlib import Path

LIB = Path(r"D:\Logix_apparel\intel_yuanbao.csv")
FIELDS = ["ID", "采集日期", "企业", "类别", "事件", "时间口径", "来源",
          "元宝口径", "证据等级", "性能数字警示", "交叉验证", "状态", "备注"]
LEVELS = ("A", "B", "C", "D")


def load_rows():
    if not LIB.exists():
        return []
    with open(LIB, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def save_rows(rows):
    with open(LIB, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def next_id(rows):
    nums = [int(r["ID"][2:]) for r in rows
            if r.get("ID", "").startswith("YB-") and r["ID"][2:].isdigit()]
    return f"YB-{(max(nums) if nums else 0) + 1:04d}"


def validate(item):
    errs = []
    if not item.get("企业"):
        errs.append("企业为空（须人工确认）")
    if item.get("证据等级") not in LEVELS:
        errs.append(f"证据等级必须是 {LEVELS}")
    if not item.get("事件"):
        errs.append("事件描述为空")
    if not item.get("时间口径") or "不明" in item.get("时间口径", ""):
        item["状态"] = "待验证（无时间戳）"
    return item, errs


def add(items):
    rows = load_rows()
    added, problems = [], []
    for it in items:
        row = dict.fromkeys(FIELDS, "")
        row.update({k: str(it.get(k, "")) for k in FIELDS if it.get(k)})
        row["ID"] = next_id(rows)
        row.setdefault("采集日期", date.today().isoformat())
        row, errs = validate(row)
        if errs:
            problems.append({"item": it, "errors": errs})
            continue
        rows.append(row)
        added.append(row)
    if added:
        save_rows(rows)
    print(f"✅ 入库 {len(added)} 条；问题 {len(problems)} 条")
    for r in added:
        print(f"   {r['ID']} [{r['证据等级']}] {r['企业']}｜{r['类别']}"
              f"｜{r['时间口径']}｜{r['事件'][:40]}")
    for p in problems:
        print(f"   ⚠ 未入库：{p['errors']} ← {str(p['item'])[:60]}")
    return added


def stats():
    rows = load_rows()
    if not rows:
        print("库为空。")
        return
    from collections import Counter
    print(f"库总量：{len(rows)} 条（{LIB}）")
    print(f"  证据等级：{dict(Counter(r['证据等级'] for r in rows))}")
    print(f"  类别：{dict(Counter(r['类别'] for r in rows))}")
    print(f"  状态：{dict(Counter(r['状态'] or '已入库' for r in rows))}")
    cos = Counter(r["企业"] for r in rows)
    print(f"  企业TOP：{dict(cos.most_common(8))}")


def list_by(company):
    rows = [r for r in load_rows() if company in r.get("企业", "")]
    print(f"「{company}」相关 {len(rows)} 条：")
    for r in rows:
        print(f"  {r['ID']} [{r['证据等级']}] {r['时间口径']} {r['类别']}"
              f"｜{r['事件'][:50]}  来源:{r['来源']}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stats"
    if cmd == "add":
        add([json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))])
    elif cmd == "import":
        add(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")))
    elif cmd == "stats":
        stats()
    elif cmd == "list":
        list_by(sys.argv[sys.argv.index("--company") + 1] if "--company" in sys.argv else "")
    else:
        print(__doc__)
