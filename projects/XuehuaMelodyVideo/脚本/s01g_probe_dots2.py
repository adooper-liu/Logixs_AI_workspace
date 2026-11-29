# -*- coding: utf-8 -*-
"""诊断：找出所有小墨点（附点/八度点），并判断它相对数字的位置。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

INK = 170
BANDS = {1: (84, 180), 2: (455, 545), 3: (790, 880), 4: (1145, 1230)}


def main() -> int:
    gray = np.asarray(Image.open(mc.SCORE_DIR / "score_raw.png").convert("L"))
    binary = gray < INK
    lab, _ = ndimage.label(binary, structure=np.ones((3, 3), dtype=int))
    objs = ndimage.find_objects(lab)
    comps = []
    for i, sl in enumerate(objs, start=1):
        ys, xs = sl
        h, w = ys.stop - ys.start, xs.stop - xs.start
        area = int((lab[sl] == i).sum())
        if area < 3:
            continue
        comps.append({"x": int(xs.start), "y": int(ys.start), "w": int(w), "h": int(h),
                      "area": area, "cx": float(xs.start + w / 2),
                      "cy": float(ys.start + h / 2), "right": int(xs.stop),
                      "bottom": int(ys.stop)})

    rows = mc.read_json(mc.WORK_DIR / "score_components.json")
    for r in rows:
        row = r["row"]
        notes = r["notes"]
        for n in notes:
            n.setdefault("right", n["x"] + n["w"])
            n.setdefault("bottom", n["y"] + n["h"])
        y0, y1 = BANDS[row]
        small = [c for c in comps
                 if c["w"] <= 16 and c["h"] <= 16 and y0 <= c["cy"] <= y1]
        print(f"行{row}: 小墨点 {len(small)} 个")
        for c in sorted(small, key=lambda d: d["cx"]):
            # 最近的数字
            best = min(notes, key=lambda n: abs(n["cx"] - c["cx"]))
            dx = c["cx"] - best["cx"]
            dy = c["cy"] - best["cy"]
            rel = ("右侧·字高中部→附点" if 8 <= dx <= 34 and -best["h"] * 0.4 <= dy <= best["h"] * 0.35
                   else "下方→低音点" if abs(dx) < 16 and dy > best["h"] * 0.25
                   else "上方→高音点" if abs(dx) < 16 and dy < -best["h"] * 0.25
                   else "其它")
            print(f"    小点 x={c['x']:>5} y={c['y']:>5} {c['w']}x{c['h']} "
                  f"最近音符#{notes.index(best):>2}(x={best['x']}) dx={dx:>6.1f} "
                  f"dy={dy:>6.1f}  {rel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
