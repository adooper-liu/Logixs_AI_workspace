# -*- coding: utf-8 -*-
"""s05d：裁出第 8 页各行的旋律线区域，肉眼确认每条线画在哪一行下面。"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

OUT = mc.WORK_DIR / "bands"
OUT.mkdir(parents=True, exist_ok=True)

base = Image.open(mc.SCORE_DIR / "slides" / "slide08.png").convert("RGB")
W, H = base.size

BANDS = {
    "row1": (200, 400),
    "row2": (400, 580),
    "row3": (570, 790),
    "row4": (760, 990),
}

for name, (y0, y1) in BANDS.items():
    im = base.crop((150, y0, W - 40, y1))
    # 放大 1.4 倍看得更清楚
    im = im.resize((int(im.width * 1.35), int(im.height * 1.35)), Image.LANCZOS)
    p = OUT / f"band_{name}.png"
    im.save(p)
    print(f"[s05d] {name}  源 y {y0}~{y1} → {p}")

# 整页缩略，标注四条曲线的 y 范围
im = base.copy()
from PIL import ImageDraw  # noqa: E402

d = ImageDraw.Draw(im)
for name, (y0, y1) in BANDS.items():
    d.rectangle([150, y0, W - 40, y1], outline=(255, 0, 0), width=3)
im.save(OUT / "bands_overview.png")
print(f"[s05d] 概览 → {OUT / 'bands_overview.png'}")
