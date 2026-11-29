# -*- coding: utf-8 -*-
"""s05c：用音高相关性实测每条旋律线属于哪一行简谱。

原理：旋律线是"音高轮廓"的图形化——线越高（y 越小）音越高。
把每条折线换算回谱面图坐标，在每行音符的 x 位置取线的 y，
与该音符的 MIDI 音高做 Pearson 相关，取相关最高的行即为归属。

比"最近的上方歌词行"启发式可靠：后者会把行 N 的线判给行 N-1。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

SCORE_X_CM, SCORE_Y_CM = 4.777, 3.604
SCORE_W_CM, SCORE_H_CM = 25.155, 13.18
SCORE_IMG_W, SCORE_IMG_H = 2825, 1484


def cm_to_score(x: float, y: float) -> tuple[float, float]:
    return ((x - SCORE_X_CM) / SCORE_W_CM * SCORE_IMG_W,
            (y - SCORE_Y_CM) / SCORE_H_CM * SCORE_IMG_H)


def poly_y_at(pts: list[tuple[float, float]], x: float) -> float | None:
    """按 x 线性插值取折线的 y（折线在 x 上单调）。"""
    if not pts or x < pts[0][0] - 1 or x > pts[-1][0] + 1:
        return None
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if x0 <= x <= x1:
            if abs(x1 - x0) < 1e-6:
                return y0
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def pearson(a: list[float], b: list[float]) -> float:
    if len(a) < 3:
        return 0.0
    x = np.asarray(a, dtype=float)
    y = np.asarray(b, dtype=float)
    if x.std() < 1e-9 or y.std() < 1e-9:
        return 0.0
    return float(np.corrcoef(x, y)[0, 1])


def main() -> int:
    tl = mc.read_json(mc.WORK_DIR / "timeline.json")
    notes = tl["notes"]
    shapes = mc.read_json(mc.WORK_DIR / "slide8_shapes.json")

    polys = []
    for s in shapes:
        if not s.get("polyline"):
            continue
        pts = [cm_to_score(x, y) for x, y in s["polyline"]]
        polys.append({"name": s["name"], "pts": pts})

    print("[s05c] 每条旋律线与各行的音高相关性：")
    best_owner: dict[str, int] = {}
    for p in polys:
        print(f"\n  {p['name']}  (点数 {len(p['pts'])})")
        scores = {}
        for r in (1, 2, 3, 4):
            rn = [n for n in notes if n["row"] == r]
            ys, ms = [], []
            for n in rn:
                yy = poly_y_at(p["pts"], n["cx"])
                if yy is None:
                    continue
                ys.append(yy)
                ms.append(float(n["midi"]))
            c = pearson(ys, ms)
            scores[r] = (c, len(ys))
            print(f"      行{r}: n={len(ys):2d}  r={c:+.3f}")
        br = max(scores, key=lambda r: scores[r][0])
        best_owner[p["name"]] = br
        print(f"    → 最佳归属：行{br}（r={scores[br][0]:+.3f}, "
              f"覆盖率 {scores[br][1]}/{sum(1 for n in notes if n['row'] == br)}）")

    print("\n[s05c] 汇总：")
    for p in polys:
        print(f"  {p['name']:>12s} → 行{best_owner[p['name']]}")

    # 每个音符的归属行覆盖率
    print("\n[s05c] 各行音符被曲线覆盖情况（按最佳归属）：")
    for r in (1, 2, 3, 4):
        owners = [n for n, rr in best_owner.items() if rr == r]
        rn = [n for n in notes if n["row"] == r]
        cover = []
        for n in rn:
            hit = any(poly_y_at(next(p for p in polys if p["name"] == nm)["pts"], n["cx"]) is not None
                      for nm in owners)
            if hit:
                cover.append(n["idx"])
        print(f"  行{r}: 曲线 {owners} → 覆盖 {len(cover)}/{len(rn)} 音符")
        if cover:
            gaps = [i for i in range(rn[0]["idx"], rn[-1]["idx"] + 1) if i not in set(cover)]
            if gaps:
                print(f"        未覆盖 idx: {gaps}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
