# -*- coding: utf-8 -*-
"""s05g：逐点打印"旋律线高度 vs 音符音高"，验证归属。

y 越小（线越高）→ 音越高 → 期望与 midi 呈负相关。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

SCORE_X_CM, SCORE_Y_CM = 4.777, 3.604
SCORE_W_CM, SCORE_H_CM = 25.155, 13.18
SCORE_IMG_W, SCORE_IMG_H = 2825, 1484

# 动画顺序推出的归属
OWNER = {
    "任意多边形 2": 1,
    "任意多边形 4": 1,
    "任意多边形 67": 2,
    "任意多边形 56": 3,
    "任意多边形 58": 3,
    "任意多边形 59": 4,
    "任意多边形 61": 4,
}


def cm_to_score(x: float, y: float) -> tuple[float, float]:
    return ((x - SCORE_X_CM) / SCORE_W_CM * SCORE_IMG_W,
            (y - SCORE_Y_CM) / SCORE_H_CM * SCORE_IMG_H)


def y_at(pts, x):
    best, bd = None, 1e9
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if x0 <= x <= x1:
            if abs(x1 - x0) < 1e-6:
                return y0
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    for px, py in pts:
        d = abs(px - x)
        if d < bd:
            best, bd = py, d
    return best


def main() -> int:
    tl = mc.read_json(mc.WORK_DIR / "timeline.json")
    notes = tl["notes"]
    shapes = mc.read_json(mc.WORK_DIR / "slide8_shapes.json")

    for s in shapes:
        if not s.get("polyline"):
            continue
        nm = s["name"]
        row = OWNER.get(nm)
        if row is None:
            continue
        pts = [cm_to_score(x, y) for x, y in s["polyline"]]
        rn = [n for n in notes if n["row"] == row]
        print(f"\n=== {nm} → 行{row} ===")
        seq = []
        for n in rn:
            yy = y_at(pts, n["cx"])
            if yy is None:
                continue
            seq.append((n["name"], n["midi"], n["cx"], yy))
        # 只打印落在曲线 x 范围内的
        inr = [t for t in seq if pts[0][0] - 5 <= t[2] <= pts[-1][0] + 5]
        for name, midi, cx, yy in inr:
            bar = "#" * max(0, int((700 - midi) / 2))
            print(f"  {name:>4s} midi={midi:3d} cx={cx:6.0f} y={yy:6.0f}  {bar}")
        import numpy as np
        if len(inr) >= 3:
            a = np.array([t[3] for t in inr], dtype=float)
            b = np.array([t[1] for t in inr], dtype=float)
            print(f"  → r(y, midi) = {float(np.corrcoef(a, b)[0, 1]):+.3f}  (n={len(inr)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
