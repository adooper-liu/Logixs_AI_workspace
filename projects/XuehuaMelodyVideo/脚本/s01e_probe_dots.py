# -*- coding: utf-8 -*-
"""诊断：附点与延长线的像素特征。

输出：
  - "5."（附点）与 "5"（无附点）两个组件的列墨迹剖面
  - 每行数字的实际 y 范围与所有扁平宽组件的 y 分布
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

INK = 170


def main() -> int:
    gray = np.asarray(Image.open(mc.SCORE_DIR / "score_raw.png").convert("L"))
    binary = gray < INK
    lab, _ = ndimage.label(binary, structure=np.ones((3, 3), dtype=int))
    objs = ndimage.find_objects(lab)

    def comp_at(x0, y0):
        for i, sl in enumerate(objs, start=1):
            ys, xs = sl
            if xs.start <= x0 < xs.stop and ys.start <= y0 < ys.stop:
                return i, sl
        return None, None

    # 行3 附点音符 "5." 在 x≈96（strip 里 #0）—— 用自动检测到的组件代替
    rows = mc.read_json(mc.WORK_DIR / "score_components.json")
    r3 = rows[2]["notes"]
    print("行3 前 6 个音符组件：")
    for n in r3[:6]:
        sl_y, sl_x = n["y"], n["x"]
        sub = binary[sl_y:sl_y + n["h"], sl_x:sl_x + n["w"]]
        prof = sub.sum(axis=0)
        print(f"  x={n['x']:>5} w={n['w']:>3} h={n['h']:>3}  列墨迹={list(prof)}")

    print("\n行3 全部音符组件列墨迹：")
    for n in r3:
        sub = binary[n["y"]:n["y"] + n["h"], n["x"]:n["x"] + n["w"]]
        prof = sub.sum(axis=0)
        print(f"  #{r3.index(n):>2} x={n['x']:>5} w={n['w']:>3} h={n['h']:>3} "
              f"剖面={list(prof)}")

    # 每行数字 y 范围 + 扁平宽组件
    bands = {1: (84, 145), 2: (455, 515), 3: (790, 855), 4: (1145, 1205)}
    print("\n扁平宽组件（h<=8, w>=12）：")
    for row, (m0, m1) in bands.items():
        rn = rows[row - 1]["notes"]
        if rn:
            dtop = min(n["y"] for n in rn)
            dbot = max(n["y"] + n["h"] for n in rn)
        else:
            dtop = dbot = 0
        print(f" 行{row}: 数字 y {dtop}~{dbot}")
        flat = []
        for i, sl in enumerate(objs, start=1):
            ys, xs = sl
            h, w = ys.stop - ys.start, xs.stop - xs.start
            if h <= 8 and w >= 12:
                flat.append((xs.start, ys.start, w, h))
        for x, y, w, h in sorted(flat, key=lambda t: t[0]):
            rel = "数字高度带" if dtop - 2 <= y <= dbot + 2 else ("数字下方" if y > dbot else "数字上方")
            print(f"    x={x:>5} y={y:>5} {w:>3}x{h}  {rel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
