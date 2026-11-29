# -*- coding: utf-8 -*-
"""诊断：连通域的 y 分布与尺寸分布，用来定行带与分类阈值。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402


def main() -> int:
    img = Image.open(mc.SCORE_DIR / "score_raw.png").convert("L")
    a = np.asarray(img)
    binary = a < 170
    lab, n = ndimage.label(binary, structure=np.ones((3, 3), dtype=int))
    objs = ndimage.find_objects(lab)
    items = []
    for i, sl in enumerate(objs, start=1):
        if sl is None:
            continue
        ys, xs = sl
        h, w = ys.stop - ys.start, xs.stop - xs.start
        area = int((lab[sl] == i).sum())
        if area < 3:
            continue
        items.append({"x": int(xs.start), "y": int(ys.start), "w": int(w), "h": int(h),
                      "area": area, "cy": ys.start + h / 2})

    print("=== y 直方图（每 10px 一格，计数）===")
    ys = np.array([i["cy"] for i in items])
    hist, edges = np.histogram(ys, bins=np.arange(0, 1500, 10))
    for h, e in zip(hist, edges):
        if h:
            print(f"  y {e:>4}-{e+10:<4} {'#' * min(h, 60)} {h}")

    print("\n=== 尺寸分布 ===")
    hs = np.array([i["h"] for i in items])
    ws = np.array([i["w"] for i in items])
    print("高度:", np.percentile(hs, [5, 25, 50, 75, 90, 95, 99]).round(1))
    print("宽度:", np.percentile(ws, [5, 25, 50, 75, 90, 95, 99]).round(1))

    print("\n=== 候选：高度 18~55 的字形，按 y 排序（每行前 8 个）===")
    g = [i for i in items if 18 <= i["h"] <= 55]
    g.sort(key=lambda d: (d["cy"], d["x"]))
    cur = None
    line = []
    for i in g:
        if cur is None or abs(i["cy"] - cur) <= 12:
            line.append(i)
            cur = i["cy"] if cur is None else cur
        else:
            print(f"  y≈{cur:.0f}: " + ", ".join(f"x{d['x']}({d['w']}x{d['h']})" for d in line[:14]))
            line = [i]
            cur = i["cy"]
    if line:
        print(f"  y≈{cur:.0f}: " + ", ".join(f"x{d['x']}({d['w']}x{d['h']})" for d in line[:14]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
