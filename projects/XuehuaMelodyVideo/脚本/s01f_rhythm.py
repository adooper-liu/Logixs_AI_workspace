# -*- coding: utf-8 -*-
"""s01f：最终版时值提取。

规则（基于实测像素特征）：
  下划线：扁平宽组件（h<=8, w>=13），位于数字底边下方 22px 内 → 1 条=八分(0.5拍) 2 条=十六分(0.25拍)
  延长线：扁平组件（h<=8, 10<=w<=45），位于数字高度带内 → 延续前一音符时值
  附点  ：独立小墨点（w<=8,h<=8），位于数字右侧、字高中上部 → ×1.5
  倚音  ：括号内音符 → 0.25 拍

产出：产出/work/score_rhythm.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import score_notes as sn  # noqa: E402

INK = 170
GRACE_COMPONENTS = {
    1: {5, 6, 18, 19},
    2: {5, 6, 12, 13, 19, 20, 27, 28},
    3: {17, 18},
    4: set(),
}


def components(binary: np.ndarray) -> list[dict]:
    lab, _ = ndimage.label(binary, structure=np.ones((3, 3), dtype=int))
    objs = ndimage.find_objects(lab)
    out = []
    for i, sl in enumerate(objs, start=1):
        if sl is None:
            continue
        ys, xs = sl
        h, w = ys.stop - ys.start, xs.stop - xs.start
        area = int((lab[sl] == i).sum())
        if area < 3:
            continue
        out.append({"x": int(xs.start), "y": int(ys.start), "w": int(w), "h": int(h),
                    "area": area, "cx": float(xs.start + w / 2), "cy": float(ys.start + h / 2),
                    "right": int(xs.stop), "bottom": int(ys.stop)})
    return out


def main() -> int:
    mc.ensure_dirs()
    gray = np.asarray(Image.open(mc.SCORE_DIR / "score_raw.png").convert("L"))
    comps = components(gray < INK)
    rows = mc.read_json(mc.WORK_DIR / "score_components.json")

    out = {}
    for r in rows:
        row = r["row"]
        notes = r["notes"]
        for n in notes:
            n.setdefault("right", n["x"] + n["w"])
            n.setdefault("bottom", n["y"] + n["h"])
        tops = np.array([n["y"] for n in notes])
        bots = np.array([n["bottom"] for n in notes])
        top_m = float(np.median(tops))
        bot_m = float(np.median(bots))

        flats = [c for c in comps if c["h"] <= 8 and c["w"] >= 10]
        unders = [c for c in flats if bot_m - 4 <= c["cy"] <= bot_m + 24 and c["w"] >= 13]
        dashes = [c for c in flats if top_m - 4 <= c["cy"] <= bot_m + 4 and c["w"] <= 45]
        dots = [c for c in comps if 7 <= c["w"] <= 12 and 7 <= c["h"] <= 12]

        grace = GRACE_COMPONENTS.get(row, set())
        items = []
        for ci, n in enumerate(notes):
            # 与数字横向重叠的下划线层数（同一条下划线可能覆盖多个数字）
            levels = set()
            for u in unders:
                ov = min(n["right"], u["right"]) - max(n["x"], u["x"])
                if ov > 0.3 * min(n["w"], u["w"]):
                    levels.add(round(u["cy"] / 5.0))
            ul = len(levels)
            base = {0: 1.0, 1: 0.5, 2: 0.25}.get(ul, 1.0)
            if ul > 2:
                base = 0.125
            dotted = any(10 <= (d["cx"] - n["cx"]) <= 36
                         and abs(d["cy"] - n["cy"]) <= 0.45 * n["h"] for d in dots)
            # 八度点：正下方 = 低音点，正上方 = 高音点
            octave = 0
            for d in dots:
                dx = d["cx"] - n["cx"]
                dy = d["cy"] - n["cy"]
                if abs(dx) <= 8 and dy > 0.5 * n["h"]:
                    octave = -1
                elif abs(dx) <= 8 and dy < -0.3 * n["h"]:
                    octave = 1
            if ci in grace:
                base = 0.25
            items.append({"comp": ci, "x": n["x"], "cx": n["cx"],
                          "beats": base * (1.5 if dotted else 1.0),
                          "underline": ul, "dotted": dotted, "grace": ci in grace,
                          "octave": octave})

        # 延长线：插到它左边最近的音符之后
        dash_items = []
        for d in dashes:
            before = [it for it in items if it["cx"] < d["cx"]]
            if not before:
                continue
            tgt = before[-1]
            dash_items.append({"after_comp": tgt["comp"], "x": d["x"], "w": d["w"],
                               "beats": tgt["beats"] / (1.5 if tgt["dotted"] else 1.0)})

        out[row] = {"items": items, "dashes": dash_items}
        total = sum(it["beats"] for it in items) + sum(d["beats"] for d in dash_items)
        print(f"行{row}: 音符 {len(items)}  延长线 {len(dash_items)}  附点 "
              f"{sum(1 for it in items if it['dotted'])}  下划线档位 "
              f"{sorted({it['underline'] for it in items})}  拍数合计 {total:.2f}")
        print("   " + " ".join(f"{it['beats']:g}" for it in items))
        if dash_items:
            print("   延长线(接在音符后): " +
                  ", ".join(f"#{d['after_comp']}+{d['beats']:g}" for d in dash_items))

    mc.write_json(mc.WORK_DIR / "score_rhythm.json", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
