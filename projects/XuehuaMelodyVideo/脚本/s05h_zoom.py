# -*- coding: utf-8 -*-
"""s05h：放大行1 右半段（3 ♯2 2 3 一带）的原谱，人工确认八度点。"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

OUT = mc.WORK_DIR / "zoom"
OUT.mkdir(parents=True, exist_ok=True)

src = Image.open(mc.SCORE_DIR / "score_raw.png").convert("RGB")
print(f"[s05h] score_raw = {src.size}")

# 行1 音符带：score py 55~165；右半段 cx 1750~2500
for tag, box in {
    "row1_right": (1750, 45, 2520, 175),
    "row1_mid": (1150, 45, 1850, 175),
    "row1_left": (60, 45, 700, 175),
}.items():
    im = src.crop(box)
    im = im.resize((int(im.width * 2.2), int(im.height * 2.2)), Image.LANCZOS)
    p = OUT / f"{tag}.png"
    im.save(p)
    print(f"[s05h] {tag}  box={box} → {p}")
