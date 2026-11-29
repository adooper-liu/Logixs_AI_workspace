# -*- coding: utf-8 -*-
"""s05j：用旋律线轮廓交叉验证「人工读谱八度」是否正确。

判据：旋律线是作者按音高画的轮廓——线越高（y 越小）音越高，
所以 y 与 midi 应呈稳定的负相关。
分别用「自动检测八度」和「人工读谱八度」算相关系数，谁让 7 条曲线全部
呈现出致的负相关，谁就是对的。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import score_notes as sn  # noqa: E402

SCORE_X_CM, SCORE_Y_CM = 4.777, 3.604
SCORE_W_CM, SCORE_H_CM = 25.155, 13.18
SCORE_IMG_W, SCORE_IMG_H = 2825, 1484

OWNER = {            # 由原作者动画顺序确定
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
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if x0 <= x <= x1:
            if abs(x1 - x0) < 1e-6:
                return y0
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return None


def r_of(ys, ms):
    if len(ys) < 3:
        return None, 0
    a = np.asarray(ys, float)
    b = np.asarray(ms, float)
    if a.std() < 1e-9 or b.std() < 1e-9:
        return None, len(ys)
    return float(np.corrcoef(a, b)[0, 1]), len(ys)


def main() -> int:
    tl = mc.read_json(mc.WORK_DIR / "timeline.json")
    notes = tl["notes"]
    shapes = mc.read_json(mc.WORK_DIR / "slide8_shapes.json")

    manual = {r: {c: (d, o, a) for c, d, o, a in sn.ROW_NOTES[r]} for r in (1, 2, 3, 4)}

    print(f"{'曲线':>12s} {'行':>2} {'n':>3} {'r(自动八度)':>12} {'r(人工八度)':>12}")
    auto_rs, man_rs = [], []
    for s in shapes:
        nm = s["name"]
        if nm not in OWNER:
            continue
        row = OWNER[nm]
        pts = [cm_to_score(x, y) for x, y in s["polyline"]]
        ys_a, ms_a, ys_m, ms_m = [], [], [], []
        for n in notes:
            if n["row"] != row:
                continue
            yy = y_at(pts, n["cx"])
            if yy is None:
                continue
            d, o, acc = manual[row][n["comp"]]
            mm = sn.note_midi(d, o, acc)
            ys_a.append(yy)
            ms_a.append(float(n["midi"]))
            ys_m.append(yy)
            ms_m.append(float(mm))
        ra, n = r_of(ys_a, ms_a)
        rm, _ = r_of(ys_m, ms_m)
        auto_rs.append(ra if ra is not None else 0)
        man_rs.append(rm if rm is not None else 0)
        print(f"{nm:>12s} {row:>2} {n:>3} {ra:>12.3f} {rm:>12.3f}")
    print(f"\n  自动八度：平均 r = {np.mean(auto_rs):+.3f}   （负=符合音高轮廓）")
    print(f"  人工八度：平均 r = {np.mean(man_rs):+.3f}")
    print(f"  人工八度下 7 条曲线全为负相关的条数：{sum(1 for r in man_rs if r < 0)}/7")
    print(f"  人工八度下 |r| > 0.5 的条数：{sum(1 for r in man_rs if abs(r) > 0.5)}/7")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
