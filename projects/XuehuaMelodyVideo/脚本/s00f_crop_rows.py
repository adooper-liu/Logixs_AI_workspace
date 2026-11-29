# -*- coding: utf-8 -*-
"""把简谱原图按行切开（含歌词行），供逐行精读。

产出：产出/score/row{N}_music.png / row{N}_lyric.png
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

# (起始 y, 结束 y) —— 基于 2825x1484 原图，行序从上到下
ROWS = {
    1: (60, 250),
    2: (400, 600),
    3: (740, 950),
    4: (1080, 1300),
}


def main() -> int:
    src = mc.SCORE_DIR / "score_raw.png"
    img = Image.open(src).convert("RGB")
    W, H = img.size
    print(f"原图 {W}x{H}")
    out_dir = mc.SCORE_DIR / "rows"
    out_dir.mkdir(parents=True, exist_ok=True)
    for n, (y0, y1) in ROWS.items():
        crop = img.crop((0, y0, W, min(y1, H)))
        p = out_dir / f"row{n}.png"
        crop.save(p)
        print(f"  行{n}: y {y0}-{y1}  → {p.name} ({crop.size[0]}x{crop.size[1]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
