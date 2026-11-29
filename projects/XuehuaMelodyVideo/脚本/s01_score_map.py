# -*- coding: utf-8 -*-
"""s01：从简谱图像提取音符位置与歌词字位置。

行带（由连通域 y 分布实测得出，原图 2825x1484）：
  谱行 1  y 84-140    歌词 1  y 185-245
  谱行 2  y 455-515   歌词 2  y 525-600
  谱行 3  y 790-855   歌词 3  y 875-945
  谱行 4  y 1145-1205 歌词 4  y 1225-1290

音符 = 谱行内 16<=宽<=30 且 30<=高<=45 的连通域（排除小节线/下划线/连音线/附点/八度点）
歌词 = 歌词行内 宽>=12 且 高>=14 的连通域

产出：产出/work/score_components.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

INK_THRESHOLD = 170

# (谱行 y0, y1, 歌词行 y0, y1)
ROW_BANDS = [
    (84, 140, 185, 245),
    (455, 515, 525, 600),
    (790, 855, 875, 945),
    (1145, 1205, 1225, 1290),
]

DIGIT_W = (16, 30)
DIGIT_H = (30, 45)
CHAR_W_MIN = 12
CHAR_H_MIN = 14


def load_gray() -> np.ndarray:
    return np.asarray(Image.open(mc.SCORE_DIR / "score_raw.png").convert("L"))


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
                    "area": area, "cx": float(xs.start + w / 2), "cy": float(ys.start + h / 2)})
    return out


def in_band(c: dict, y0: int, y1: int) -> bool:
    """连通域垂直范围是否与该行带相交（以中心判定，防跨行误入）。"""
    return y0 <= c["cy"] <= y1


def main() -> int:
    mc.ensure_dirs()
    gray = load_gray()
    comps = components(gray < INK_THRESHOLD)

    rows = []
    for ri, (m0, m1, l0, l1) in enumerate(ROW_BANDS):
        notes = [c for c in comps
                 if in_band(c, m0, m1)
                 and DIGIT_W[0] <= c["w"] <= DIGIT_W[1]
                 and DIGIT_H[0] <= c["h"] <= DIGIT_H[1]]
        notes.sort(key=lambda d: d["x"])
        # 八度点：谱行上下 18px 内、极小的连通域
        dots = [c for c in comps
                if c["w"] <= 8 and c["h"] <= 8
                and (m0 - 22 <= c["cy"] <= m1 + 22)]
        chars = [c for c in comps
                 if in_band(c, l0, l1) and c["w"] >= CHAR_W_MIN and c["h"] >= CHAR_H_MIN]
        chars.sort(key=lambda d: d["x"])
        rows.append({
            "row": ri + 1,
            "notes": notes,
            "dots": dots,
            "chars": chars,
        })
        print(f"行{ri+1}: 音符 {len(notes)} 个, 歌词块 {len(chars)} 个, 小点 {len(dots)} 个")

    mc.write_json(mc.WORK_DIR / "score_components.json", rows)

    # 画一张标注图：给音符和歌词块编号，便于核对
    img = Image.open(mc.SCORE_DIR / "score_raw.png").convert("RGB")
    from PIL import ImageDraw
    dr = ImageDraw.Draw(img)
    for r in rows:
        for i, n in enumerate(r["notes"]):
            dr.ellipse([n["x"] - 3, n["y"] - 3, n["x"] + n["w"] + 3, n["y"] + n["h"] + 3],
                       outline=(255, 0, 0), width=3)
            dr.text((n["x"], n["y"] - 22), str(i), fill=(0, 120, 255))
        for i, c in enumerate(r["chars"]):
            dr.rectangle([c["x"] - 2, c["y"] - 2, c["x"] + c["w"] + 2, c["y"] + c["h"] + 2],
                         outline=(0, 160, 0), width=2)
            dr.text((c["x"], c["y"] + c["h"] + 1), str(i), fill=(0, 160, 0))
    out = mc.SCORE_DIR / "score_annotated.png"
    img.save(out)
    print(f"[标注图] → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
