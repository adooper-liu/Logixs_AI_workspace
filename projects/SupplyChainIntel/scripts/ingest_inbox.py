"""
SupplyChainIntel · 收件合并脚本
把 inbox/snap_<域>_<日期>.csv|xlsx 快照合并进 master/suppliers_current.csv。

用法：
  python ingest_inbox.py                # 干跑：所有快照只出差异报告，不写盘
  python ingest_inbox.py --apply        # 正式合并：备份→写历史库→更新主档→记日志
  python ingest_inbox.py --file xxx.csv # 只处理指定快照
  python ingest_inbox.py --accept-new   # 允许把「新增」候选写入主档（默认跳过并报告）
"""
import json
import re
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(r"D:\Logixs_AI_workspace\projects\SupplyChainIntel")
DATA = Path(r"D:\Logix_supply_chain")
MASTER_CSV = DATA / "master" / "suppliers_current.csv"
DB_PATH = DATA / "master" / "intel.sqlite"
DIFF_DIR = DATA / "master" / "diffs"
LOG_MD = DATA / "master" / "update_log.md"
BACKUP_DIR = DATA / "master" / "backup"
INBOX = DATA / "inbox"

CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
GROUPS = CFG["domains"]["suppliers"]["field_groups"]
BASELINE = CFG["domains"]["suppliers"]["baseline"]

APPLY = "--apply" in sys.argv
ACCEPT_NEW = "--accept-new" in sys.argv
ONLY = None
if "--file" in sys.argv:
    ONLY = Path(sys.argv[sys.argv.index("--file") + 1])

SYS_COLS = {"工商_来源", "工商_更新日期", "业绩_来源", "业绩_更新日期",
            "联系_来源", "联系_更新日期", "最近更新"}
ALERT_JUMP = 0.5      # 数值跳变>50% 告警
ALERT_FIELDS = {"风险等级", "统一社会信用代码"}  # 必告警字段


def norm_name(s):
    if pd.isna(s):
        return ""
    s = str(s).replace("\n", " ")
    s = re.sub(r"\s+", "", s)
    return s.replace("（", "(").replace("）", ")")


def domain_of(fname: str):
    m = re.match(r"snap_([^.]+?)_", fname)
    return m.group(1) if m else None


def load_snapshot(p: Path):
    df = pd.read_csv(p, dtype=str, encoding="utf-8-sig") if p.suffix.lower() == ".csv" \
        else pd.read_excel(p, dtype=str)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def diff_snapshot(snap: Path, master: "pd.DataFrame", idx: dict, new_rows: list) -> dict:
    """单快照差异计算：域校验、字段白名单过滤、变更与告警判定。"""
    dom = domain_of(snap.name)
    if not dom or dom not in GROUPS:
        return {
            "file": snap.name,
            "error": f"文件名无法解析数据域（snap_<域>_日期.csv）或域未知：{dom}",
        }
    allowed = set(GROUPS[dom])
    df = load_snapshot(snap)
    rep = {"file": snap.name, "domain": dom, "rows": len(df),
           "unmatched": [], "new": [], "ignored_cols": [],
           "changes": [], "alerts": []}
    ignored = [c for c in df.columns
               if c not in allowed and c != "企业名称" and c not in SYS_COLS]
    if ignored:
        rep["ignored_cols"] = ignored

    for _, r in df.iterrows():
        key = norm_name(r.get("企业名称"))
        if not key:
            continue
        updates = {c: str(r[c]).strip() for c in df.columns
                   if c in allowed and pd.notna(r[c]) and str(r[c]).strip() != ""}
        if key not in idx:
            rep["unmatched"].append(key)
            if ACCEPT_NEW and updates:
                new_rows.append({"企业名称": key, **updates, "_domain": dom})
                rep["new"].append(key)
            continue
        i = idx[key]
        sid = master.at[i, "供应商ID"]
        for col, val in updates.items():
            old = master.at[i, col]
            if str(old).strip() == val:
                continue
            chg = {"id": sid, "name": master.at[i, "企业名称"],
                   "field": col, "old": old, "new": val}
            chg["alert"] = judge_alert(col, old, val)
            rep["changes"].append(chg)
            if chg["alert"]:
                rep["alerts"].append({"id": sid, "text": chg["alert"]})
    return rep


def judge_alert(col: str, old: str, val: str):
    """变更告警判定：必告警字段直报；数值跳变>50% 告警；其余 None。"""
    if col in ALERT_FIELDS:
        return f"关键字段变更：{col} {old} → {val}"
    try:
        o, n = float(old), float(val)
        if o != 0 and abs(n - o) / abs(o) > ALERT_JUMP:
            return f"数值跳变>50%：{col} {old} → {val}"
    except (ValueError, TypeError):
        pass
    return None


def print_report(report: dict, n_new: int) -> None:
    """汇总打印差异报告（干跑与正式合并共用）。"""
    snaps = report["snapshots"]
    total_chg = sum(len(r.get("changes", [])) for r in snaps)
    total_alert = sum(len(r.get("alerts", [])) for r in snaps)
    total_un = sum(len(r.get("unmatched", [])) for r in snaps)
    print(f"快照 {len(snaps)} 个 ｜ 变更 {total_chg} ｜ 告警 {total_alert} "
          f"｜ 未匹配 {total_un} ｜ 新增候选 {n_new}")
    for r in snaps:
        if "error" in r:
            print(f"  [错误] {r['file']}: {r['error']}")
            continue
        print(f"  {r['file']} ({r.get('domain')}): "
              f"变更{len(r.get('changes', []))} 告警{len(r.get('alerts', []))} "
              f"未匹配{len(r.get('unmatched', []))} 忽略列{r.get('ignored_cols', [])}")
        for a in r.get("alerts", [])[:10]:
            print(f"    ⚠ {a['text']}")
        for u in r.get("unmatched", [])[:10]:
            print(f"    ? 未匹配: {u}")


def backup_master() -> Path:
    """合并前备份主档，保留最近 10 份。"""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    bak = BACKUP_DIR / f"suppliers_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    shutil.copy2(MASTER_CSV, bak)
    while len(list(BACKUP_DIR.glob("suppliers_*.csv"))) > 10:
        oldest = min(BACKUP_DIR.glob("suppliers_*.csv"), key=lambda p: p.stat().st_mtime)
        oldest.unlink()
    return bak


def apply_changes(report: dict, master: "pd.DataFrame", idx: dict, con, ts: str, bak: Path,
                  new_rows: list) -> None:
    """正式合并：写历史库 → 更新主档 → 新增候选入库 → 写 CSV → 追加日志。"""
    today = datetime.now().strftime("%Y-%m-%d")
    log_lines = [f"\n## {ts}\n", f"- 备份：{bak.name}\n"]
    for r in report["snapshots"]:
        if "error" in r:
            log_lines.append(f"- ⚠ 跳过 {r['file']}: {r['error']}\n")
            continue
        dom = r["domain"]
        src_col, date_col = f"{dom}_来源", f"{dom}_更新日期"
        n_chg = 0
        for chg in r.get("changes", []):
            i = idx[norm_name(chg["name"])]
            master.at[i, chg["field"]] = chg["new"]
            con.execute(
                "INSERT INTO history (ts,snapshot,supplier_id,supplier_name,field,old,new) "
                "VALUES (?,?,?,?,?,?,?)",
                (ts, r["file"], chg["id"], chg["name"], chg["field"], chg["old"], chg["new"]))
            n_chg += 1
        if n_chg:
            src = r["file"]
            for i in {idx[norm_name(c["name"])] for c in r.get("changes", [])}:
                if src_col in master.columns:
                    master.at[i, src_col] = src
                    master.at[i, date_col] = today
                master.at[i, "最近更新"] = today
        log_lines.append(
            f"- {r['file']}（{dom}）：变更 {n_chg}，告警 {len(r.get('alerts', []))}，"
            f"未匹配 {len(r.get('unmatched', []))}\n")

    if new_rows and ACCEPT_NEW:
        next_no = max(int(re.sub(r"\D", "", x) or 0) for x in master["供应商ID"]) + 1
        for nr in new_rows:
            dom = nr.pop("_domain")
            row = {c: "" for c in master.columns if c != "_key"}
            row.update({k: v for k, v in nr.items() if k in master.columns})
            row["供应商ID"] = f"SL-{next_no:04d}"
            next_no += 1
            today_col = f"{dom}_更新日期"
            if today_col in row:
                row[today_col] = today
            row["最近更新"] = today
            master = pd.concat([master.drop(columns=["_key"]),
                                pd.DataFrame([row])[
                                    master.columns.drop("_key") if "_key" in master.columns
                                    else master.columns]],
                               ignore_index=True)
        log_lines.append(f"- 新增 {len(new_rows)} 家（--accept-new）\n")

    out_csv = master.drop(columns=["_key"], errors="ignore")
    out_csv.to_csv(MASTER_CSV, index=False, encoding="utf-8-sig")
    con.commit()
    con.close()
    LOG_MD.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_MD, "a", encoding="utf-8") as f:
        f.writelines(log_lines)
    print(f"✅ 合并完成：备份 {bak.name} ｜ 日志 → {LOG_MD.name}")


def main():
    if not MASTER_CSV.exists():
        sys.exit("主档不存在，先运行 seed_from_xlsx.py")
    snaps = [p for p in sorted(INBOX.glob("snap_*.*")) if p.suffix.lower() in (".csv", ".xlsx")]
    if ONLY:
        snaps = [ONLY]
    if not snaps:
        sys.exit(f"inbox 无快照：{INBOX}")

    master = pd.read_csv(MASTER_CSV, dtype=str, encoding="utf-8-sig").fillna("")
    master["_key"] = master["企业名称"].map(norm_name)
    idx = {k: i for i, k in enumerate(master["_key"])}

    con = sqlite3.connect(DB_PATH)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    report = {"run": ts, "snapshots": []}
    new_rows = []
    for snap in snaps:
        report["snapshots"].append(diff_snapshot(snap, master, idx, new_rows))

    print_report(report, len(new_rows))

    if not APPLY:
        DIFF_DIR.mkdir(parents=True, exist_ok=True)
        out = DIFF_DIR / f"dryrun_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
        out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"干跑完成，差异报告 → {out}（确认后加 --apply 执行合并）")
        return

    bak = backup_master()
    apply_changes(report, master, idx, con, ts, bak, new_rows)


if __name__ == "__main__":
    main()
