r"""
SupplyChainIntel · 闸门与周任务预警
从 90天开发作战表_双航道合并.xlsx 提取 13 周排期与三道闸门，
按起点 2026-12-01（W1 周一）换算日历日期，输出当期预警。

用法：
  python gate_alert.py              # 当期预警（今日在执行窗口内）
  python gate_alert.py --date 2026-12-15   # 模拟某天运行
  python gate_alert.py --all        # 全 13 周时间线预览
  python gate_alert.py --json out.json   # 另存 JSON（供定时任务/机器人消费）
"""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

DATA = Path(r"D:\Logix_supply_chain")
SRC = DATA / "90天开发作战表_双航道合并.xlsx"
OUT_LOG = DATA / "master" / "alerts.log"
START_MONDAY = date(2026, 12, 1)  # 作战表锚点：W1 周一（12-01 周二？——见 get_week 校正）

GATES = [  # 来自「闸门与风险」表：三道闸门判定细则
    {"gate": "闸门1 报价关", "week": 4, "standard": "≥3家可比价；差价>15%已归因（规格/材质/MOQ）",
     "fail": "未归因家淘汰，不进寄样"},
    {"gate": "闸门2 测试关", "week": 8, "standard": "测试项覆盖该品类退货主因；退货率>2.5一律淘汰",
     "fail": "淘汰并记黑名单，次年不触达"},
    {"gate": "闸门3 定样关", "week": 11,
     "standard": "色卡/材质/结构/机芯全锁并封样；春夏款留足生产期",
     "fail": "延后即整季作废，宁可减款不可延期"},
]

REDLINES = [  # 五条风险红线（阈值列）
    "高退货：退货率>2.5 一律 W8 淘汰，不因爆品多放宽",
    "认证缺失：CE/UL/EN71 编号 W6 前完成查证，无证家降级备用",
    "季节错配：春夏款 W11（次年3月底）前定样，错过整季作废",
    "寄样单点：同款必须≥2家并行寄样",
    "产能误判：在册仅1款的供应商不当主力谈，首触必问月产能",
]


def get_week(d: date):
    """起点 W1 周一 = 2026-11-30（12-01 是周二，作战表起点以周一计）。"""
    start = date(2026, 11, 30)
    delta = (d - start).days
    if delta < 0:
        return None
    return delta // 7 + 1, start + timedelta(days=(delta // 7) * 7)


def load_schedule():
    w = pd.read_excel(SRC, "周排期_按人按周", header=3).fillna("")
    tasks = []
    for _, r in w.iterrows():
        role = str(r["责任人/角色"]).strip()
        if not role or role.startswith("说明"):
            continue
        for i in range(1, 14):
            v = str(r[f"W{i}"]).strip()
            if v and v != "nan":
                tasks.append({"week": i, "role": role, "task": v})
    return tasks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    today = date.fromisoformat(a.date) if a.date else date.today()
    cur = get_week(today)
    tasks = load_schedule()

    lines = [f"闸门预警 · 生成于 {today.isoformat()}"]
    report = {"date": today.isoformat(), "current_week": cur[0] if cur else None,
              "gates": [], "week_tasks": [], "gate_status": []}

    if a.all:
        lines.append("── 13 周时间线 ──")
        for wk in range(1, 14):
            monday = date(2026, 11, 30) + timedelta(weeks=wk - 1)
            gs = [g["gate"] for g in GATES if g["week"] == wk]
            ts = [f"{t['role']}：{t['task']}" for t in tasks if t["week"] == wk]
            lines.append(f"W{wk}（{monday.isoformat()} 起）{'  ◆' + '、'.join(gs) if gs else ''}")
            for t in ts:
                lines.append(f"   · {t}")
        report["timeline"] = lines
    elif cur is None:
        lines.append(f"今日 {today.isoformat()} 在作战表起点（2026-11-30）之前。")
    else:
        wk, monday = cur
        sunday = monday + timedelta(days=6)
        lines.append(f"当前：W{wk}（{monday.isoformat()} ~ {sunday.isoformat()}）")
        # 本周任务
        wk_tasks = [t for t in tasks if t["week"] == wk]
        lines.append(f"本周任务 {len(wk_tasks)} 项：")
        report["week_tasks"] = wk_tasks
        for t in wk_tasks:
            mark = "★" if "闸门" in t["task"] else "·"
            lines.append(f"  {mark} {t['role']}：{t['task']}")
        # 闸门倒计时
        for g in GATES:
            gmonday = date(2026, 11, 30) + timedelta(weeks=g["week"] - 1)
            days = (gmonday - today).days
            status = ("本周！★" if g["week"] == wk else
                      f"剩 {days} 天" if days > 0 else f"已过 {g['week'] - wk} 周")
            report["gate_status"].append({**g, "gate_monday": gmonday.isoformat(),
                                          "days_until": days, "status": status})
            mark = '★' if g['week'] == wk else '◇'
            lines.append(f"  {mark} {g['gate']}（W{g['week']}，{gmonday.isoformat()}）：{status}")
            lines.append(f"     判定：{g['standard']} ｜ 不达标：{g['fail']}")
        # 上一闸门未过提示
        last = [g for g in GATES if g["week"] < wk]
        if last and wk not in [g["week"] for g in GATES]:
            lines.append(
                f"  （上一闸门 {last[-1]['gate']} 应已过，若未判定请回查「闸门与风险」表）")

    text = "\n".join(lines)
    print(text)
    if a.json:
        Path(a.json).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    if not a.all:
        OUT_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(OUT_LOG, "a", encoding="utf-8") as f:
            f.write(text + "\n" + "─" * 40 + "\n")


if __name__ == "__main__":
    main()
