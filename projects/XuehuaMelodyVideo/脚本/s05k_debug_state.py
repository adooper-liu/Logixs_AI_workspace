# -*- coding: utf-8 -*-
"""s05k：打印渲染器在指定时刻的逐线状态，用于排查"线没画全"。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import s05_render as R  # noqa: E402

tl = mc.read_json(mc.WORK_DIR / "timeline.json")
notes = tl["notes"]
lc = mc.read_json(mc.WORK_DIR / "lyric_chars.json")
lyric_chars = {int(k): v for k, v in lc.items()}
lyric_of = R.align_notes_to_lyrics(notes, lyric_chars)

lines = R.build_lines()
for ln in lines:
    marks = []
    x_lo = ln["pts"][0][0] - 10
    x_hi = ln["pts"][-1][0] + 10
    for n in notes:
        if n["row"] != ln["row"]:
            marks.append(None)
            continue
        nx = R.score_to_video(n["cx"], n["cy"])[0]
        if not (x_lo <= nx <= x_hi):
            marks.append(None)
            continue
        best, bd = 0, 1e9
        for i, (px, _py) in enumerate(ln["pts"]):
            d = abs(px - nx)
            if d < bd:
                best, bd = i, d
        marks.append((n["idx"], best))
    ln["marks"] = marks

times = [(n["t_start"], n["t_end"]) for n in notes]
for t in (8.0, 11.5, 18.0, 24.0, 36.0):
    print(f"\n--- t={t}s ---")
    for ln in lines:
        marks = [m for m in ln["marks"] if m is not None]
        done = [(times[nid][0], pos, nid) for nid, pos in marks if times[nid][0] <= t]
        if not done:
            print(f"  {ln['name']}: 未开始")
            continue
        last_t, last_pos, last_nid = max(done, key=lambda z: z[1])
        head_x = ln["pts"][min(last_pos, len(ln["pts"]) - 1)][0]
        print(f"  {ln['name']}: 已画 {len(done)}/{len(marks)} 音符，"
              f"末音 idx{last_nid}@{last_t:.2f}s  pos={last_pos}  head_x={head_x:.0f} "
              f"(线 x {ln['pts'][0][0]:.0f}~{ln['pts'][-1][0]:.0f})")
