# -*- coding: utf-8 -*-
"""画出高通后的基频轮廓（阶梯化），并叠加谱面旋律音高，便于目视核对。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import score_notes as sn  # noqa: E402
from s03_align import track_f0


def main() -> int:
    times, f0, voiced, runs = track_f0()
    W, H = 1800, 700
    img = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(img)
    ml, mr, mt, mb = 70, 30, 30, 60

    lo_m, hi_m = 50.0, 82.0

    def x_of(t):
        return ml + (W - ml - mr) * (t - times[0]) / (times[-1] - times[0])

    def y_of(midi):
        return mt + (H - mt - mb) * (hi_m - midi) / (hi_m - lo_m)

    for m in range(50, 83):
        y = y_of(m)
        col = (235, 235, 235) if m % 12 else (200, 200, 200)
        dr.line([(ml, y), (W - mr, y)], fill=col)
        dr.text((8, y - 7), sn.note_name(m), fill=(120, 120, 120))

    # 谱面旋律（按等间距画出，仅作形态参考）
    notes = []
    comps = mc.read_json(mc.WORK_DIR / "score_components.json")
    by_row = {r["row"]: r["notes"] for r in comps}
    for row in sorted(sn.ROW_NOTES):
        for ci, deg, octv, acc in sn.ROW_NOTES[row]:
            notes.append(sn.note_midi(deg, octv, acc))
    step = (W - ml - mr) / len(notes)
    for i, m in enumerate(notes):
        x = ml + step * (i + 0.5)
        dr.ellipse([x - 3, y_of(m) - 3, x + 3, y_of(m) + 3], fill=(220, 120, 0))

    # 检出基频（阶梯：按音高变化分段画横线）
    seg_start = None
    seg_midi = None
    for t, v, vo in zip(times, f0, voiced):
        if vo and np.isfinite(v) and v > 0:
            m = float(mc.hz_to_midi(v))
            if seg_midi is None:
                seg_midi, seg_start = m, t
            elif abs(m - seg_midi) > 0.7:
                dr.line([(x_of(seg_start), y_of(seg_midi)), (x_of(t), y_of(seg_midi))],
                        fill=(30, 90, 210), width=3)
                seg_midi, seg_start = m, t
        else:
            if seg_midi is not None:
                dr.line([(x_of(seg_start), y_of(seg_midi)), (x_of(t), y_of(seg_midi))],
                        fill=(30, 90, 210), width=3)
                seg_midi = None

    dr.text((ml, H - 40), "0s", fill=(80, 80, 80))
    for s in range(10, 80, 10):
        dr.text((x_of(s) - 8, H - 40), f"{s}s", fill=(80, 80, 80))
    out = mc.WORK_DIR / "f0_contour.png"
    img.save(out)
    print(f"[图] → {out}")
    print(f"[图] 橙点=谱面旋律({len(notes)}个) 蓝线=检出基频 音高段={len(runs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
