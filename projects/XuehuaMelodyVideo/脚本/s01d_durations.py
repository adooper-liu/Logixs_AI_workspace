# -*- coding: utf-8 -*-
"""s01d：从谱面图像提取每个音符的时值信息。

  下划线：符干下方 1 条 = 八分(0.5 拍)，2 条 = 十六分(0.25 拍)，无 = 四分(1 拍)
  附点  ：数字右侧分离的小墨点 → ×1.5
  延长线：与数字同高、横向较宽的短横（"-"）→ 延续前一个音符的时值
  倚音  ：括号内音符 → 0.25 拍

产出：产出/work/score_durations.json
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

INK_THRESHOLD = 170

# 每行：(谱行 y0, y1)
ROW_BANDS = [(84, 140), (455, 515), (790, 855), (1145, 1205)]

# 括号内音符（倚音）：(行, 组件序号)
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


def has_separate_dot(gray: np.ndarray, c: dict) -> bool:
    """组件右侧是否分离出一个小墨点（附点）。"""
    sub = gray[c["y"]:c["bottom"], c["x"]:c["right"]] < INK_THRESHOLD
    if sub.shape[1] < 8:
        return False
    colink = sub.sum(axis=0)
    nz = np.where(colink > 0)[0]
    if len(nz) == 0:
        return False
    # 找墨迹列的连续段
    runs = []
    start = nz[0]
    prev = nz[0]
    for v in nz[1:]:
        if v > prev + 1:
            runs.append((start, prev))
            start = v
        prev = v
    runs.append((start, prev))
    if len(runs) < 2:
        return False
    # 最右侧一段很窄且短 → 附点
    last = runs[-1]
    return (last[1] - last[0] + 1) <= 5


def main() -> int:
    mc.ensure_dirs()
    gray = np.asarray(Image.open(mc.SCORE_DIR / "score_raw.png").convert("L"))
    comps = components(gray < INK_THRESHOLD)
    notes_by_row = mc.read_json(mc.WORK_DIR / "score_components.json")

    result = {}
    for ri, (m0, m1) in enumerate(ROW_BANDS):
        row = ri + 1
        row_notes = notes_by_row[ri]["notes"]
        for n in row_notes:
            n.setdefault("right", n["x"] + n["w"])
            n.setdefault("bottom", n["y"] + n["h"])
        # 下划线：谱行下方 25px 内，扁平且较宽
        unders = [c for c in comps
                  if c["h"] <= 7 and c["w"] >= 13 and (m1 - 6) <= c["cy"] <= (m1 + 30)]
        # 延长线：与数字同高、扁平
        dashes = [c for c in comps
                  if c["h"] <= 7 and c["w"] >= 13 and m0 <= c["cy"] <= m1]
        grace = GRACE_COMPONENTS.get(row, set())

        beats = []
        for n in row_notes:
            ci = row_notes.index(n)
            ul = sum(1 for u in unders if u["x"] <= n["cx"] <= u["right"])
            base = {0: 1.0, 1: 0.5, 2: 0.25}.get(ul, 1.0)
            dotted = has_separate_dot(gray, n)
            if ci in grace:
                base = 0.25
            beats.append({
                "comp": ci, "beats": base * (1.5 if dotted else 1.0),
                "underline": ul, "dotted": dotted, "grace": ci in grace,
                "x": n["x"], "cx": n["cx"],
            })

        # 延长线插在它左侧最近的音符之后
        dash_list = []
        for d in dashes:
            before = [b for b in beats if b["cx"] < d["cx"]]
            if not before:
                continue
            tgt = before[-1]
            dash_list.append({"x": d["x"], "after_comp": tgt["comp"], "w": d["w"]})
        result[row] = {"beats": beats, "dashes": dash_list}

        total = sum(b["beats"] for b in beats)
        print(f"行{row}: {len(beats)} 个音符组件，{len(dashes)} 条延长线，"
              f"下划线分布={sorted({b['underline'] for b in beats})}，附点数="
              f"{sum(1 for b in beats if b['dotted'])}，倚音数={len(grace)}，"
              f"拍数合计={total:.2f}")
        for b in beats:
            flag = (" grace" if b["grace"] else "") + (" dot" if b["dotted"] else "")
            print(f"   #{b['comp']:>3} x={b['cx']:>7.1f}  {b['beats']:.2f}拍 "
                  f"(下划线{b['underline']}){flag}")

    mc.write_json(mc.WORK_DIR / "score_durations.json", result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
