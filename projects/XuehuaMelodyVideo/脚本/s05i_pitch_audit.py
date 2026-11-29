# -*- coding: utf-8 -*-
"""s05i：逐音打印 timeline 的音高来源，对账人工读谱表与自动八度检测。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import score_notes as sn  # noqa: E402

tl = mc.read_json(mc.WORK_DIR / "timeline.json")
notes = tl["notes"]


def auto_octave(row: int, comp: int) -> int | None:
    """timeline 里每个音符都带了自动检测出来的八度点。"""
    for n in notes:
        if n["row"] == row and n["comp"] == comp:
            return n["octave"]
    return None


for r in (1, 2, 3, 4):
    print(f"\n=== 行{r} ===")
    print(f"{'idx':>3} {'comp':>4} {'deg':>3} {'人工oct':>6} {'自动oct':>6} {'midi':>4} {'name':>5} {'cx':>6}")
    manual = {c: (d, o, a) for c, d, o, a in sn.ROW_NOTES[r]}
    for n in [x for x in notes if x["row"] == r]:
        c = n["comp"]
        d, o, a = manual[c]
        ao = auto_octave(r, c)
        flag = ""
        if ao is not None and ao != o:
            flag = "  <<< 不一致"
        print(f"{n['idx']:>3} {c:>4} {n['degree']:>3} {o:>6} {str(ao):>6} {n['midi']:>4} "
              f"{n['name']:>5} {n['cx']:>6.0f}{flag}")
