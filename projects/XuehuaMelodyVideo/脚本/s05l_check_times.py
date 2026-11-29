# -*- coding: utf-8 -*-
"""s05l：检查两遍逐音时间的连续性/单调性，定位异常音符。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

tl = mc.read_json(mc.WORK_DIR / "timeline.json")
notes = tl["notes"]

for tag, sk, ek, fk in (("第一遍", "t_start", "t_end", "fit"),
                        ("第二遍", "p2_start", "p2_end", "p2_fit")):
    print(f"\n=== {tag} ===")
    prev = None
    bad = []
    for n in notes:
        s, e = n[sk], n[ek]
        if e < s:
            bad.append((n["idx"], n["row"], n["name"], s, e, "结束早于开始"))
        if prev is not None and s < prev - 1e-6:
            bad.append((n["idx"], n["row"], n["name"], s, prev, "起点倒退"))
        prev = e
    print(f"  时间范围 {notes[0][sk]:.2f} ~ {notes[-1][ek]:.2f}s   异常 {len(bad)} 处")
    for b in bad[:20]:
        print(f"    idx{b[0]} 行{b[1]} {b[2]:>4}  start={b[3]:.3f} end={b[4]:.3f}  {b[5]}")
    # 各行区间
    for r in (1, 2, 3, 4):
        rn = [n for n in notes if n["row"] == r]
        print(f"  行{r}: {rn[0][sk]:6.2f} ~ {rn[-1][ek]:6.2f}  "
              f"拟合 最低 {min(n[fk] for n in rn):.3f}")
