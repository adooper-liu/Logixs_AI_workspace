# -*- coding: utf-8 -*-
"""歌词逐字定位（列投影切分法）。

为什么不用连通域：谱面里 CJK 连通域高矮不一（h≈27~53），
固定阈值筛不准 4 行（行1 只检出 9 个字、应 22 个）。

列投影法：把歌词带二值化后按列求和，笔画覆盖到的列记 1，
字与字之间的空列形成 0 谷，按谷切分就得到字框，对中文比连通域稳得多。

用法：python lyric_map.py
产出：产出/work/lyric_chars.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import score_notes as sn  # noqa: E402

# 歌词带在谱面图（2825x1484）里的 y 范围
LYRIC_BANDS = {1: (185, 250), 2: (525, 600), 3: (875, 950), 4: (1225, 1295)}
INK = 170          # 二值化阈值
GAP_MIN = 4        # 列间隔 >= 该值视为字间空隙
MIN_H = 16         # 字框最小高度
PUNCT_RATIO = 0.55  # 高度低于整行最大高度该比例 → 判为标点


def split_row(gray: np.ndarray, y0: int, y1: int) -> list[dict]:
    band = gray[y0:y1]
    binary = band < INK
    col = binary.sum(axis=0)
    nz = np.nonzero(col)[0]
    if len(nz) == 0:
        return []
    # 按 0 谷切分
    groups: list[list[int]] = [[nz[0]]]
    for x in nz[1:]:
        if x - groups[-1][-1] > GAP_MIN:
            groups.append([x])
        else:
            groups[-1].append(x)
    out = []
    for g in groups:
        x0, x1 = g[0], g[-1]
        sub = binary[:, x0:x1 + 1]
        rows = np.nonzero(sub.sum(axis=1))[0]
        if len(rows) == 0:
            continue
        yy0 = y0 + rows[0]
        yy1 = y0 + rows[-1]
        h = yy1 - yy0 + 1
        if h < MIN_H:
            continue
        out.append({"x0": int(x0), "x1": int(x1), "cx": float((x0 + x1) / 2),
                    "y0": int(yy0), "y1": int(yy1), "h": int(h),
                    "cy": float((yy0 + yy1) / 2)})
    return out


def main() -> int:
    gray = np.asarray(Image.open(mc.SCORE_DIR / "score_raw.png").convert("L"))
    result: dict[str, list[dict]] = {}
    for row, (y0, y1) in LYRIC_BANDS.items():
        chars = split_row(gray, y0, y1)
        if not chars:
            continue
        maxh = max(c["h"] for c in chars)
        for c in chars:
            c["is_punct"] = c["h"] < PUNCT_RATIO * maxh
        result[str(row)] = chars
        n_txt = len(sn.ROW_LYRICS[row])
        n_real = sum(1 for c in chars if not c["is_punct"])
        print(f"[lyric] 行{row}: 检出 {len(chars)} 个字形（其中汉字 {n_real}，"
              f"标点 {len(chars) - n_real}），歌词文本 {n_txt} 字")
        print("        " + "  ".join(f"{c['cx']:.0f}{'·' if c['is_punct'] else ''}"
                                  for c in chars))

    mc.write_json(mc.WORK_DIR / "lyric_chars.json", result)
    print(f"[lyric] → {mc.WORK_DIR / 'lyric_chars.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
