# -*- coding: utf-8 -*-
"""s06_export_calibration.py：导出人工抽听校准表。

交付给客户/接单方逐音核对与微调。表里给出每一音在两遍范唱中的
起止时间与音高，人工把偏差填进"人工修正"列即可。

用法：python s06_export_calibration.py
产出：产出/雪花带来冬天的梦_旋律线页_校准表.csv
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

OUT = mc.OUT_DIR / "雪花带来冬天的梦_旋律线页_校准表.csv"

HEADER = [
    "序号", "行", "级数", "音名", "谱面X(px)",
    "演唱开始(秒)", "演唱结束(秒)", "贴合度",
    "修正开始(秒)", "修正结束(秒)", "备注",
]


def main() -> int:
    tl = mc.read_json(mc.WORK_DIR / "timeline.json")
    notes = tl["notes"]
    p1 = tl["passes"][0]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(HEADER)
        for n in notes:
            w.writerow([
                n["idx"], n["row"], n["degree"], n["name"], int(n["x"]),
                round(n["t_start"], 3), round(n["t_end"], 3), round(n["fit"], 3),
                "", "", "",
            ])
    print(f"[s06] 演唱段：起点 {p1['t0']:.2f}s / {p1['tempo']:.1f} BPM"
          f"（贴合率 {p1.get('score', 0):.1%}）")
    if len(tl["passes"]) > 1:
        p2 = tl["passes"][1]
        print(f"[s06] 第二遍：起点 {p2['t0']:.2f}s / {p2['tempo']:.1f} BPM")
    print(f"[s06] 演唱起止 {notes[0]['t_start']:.2f}s ~ {notes[-1]['t_end']:.2f}s")
    print(f"[s06] {len(notes)} 行 → {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
