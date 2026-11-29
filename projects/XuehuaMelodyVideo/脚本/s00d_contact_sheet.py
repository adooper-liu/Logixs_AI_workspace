# -*- coding: utf-8 -*-
"""把若干帧拼成一张联络表（contact sheet），一张图看全时间线变化。"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402


def contact_sheet(paths: list[Path], labels: list[str], out: Path,
                  cols: int = 3, cell_w: int = 640) -> None:
    ims = [Image.open(p).convert("RGB") for p in paths]
    if not ims:
        return
    ratio = ims[0].height / ims[0].width
    cell_h = int(cell_w * ratio)
    rows = (len(ims) + cols - 1) // cols
    pad = 26
    sheet = Image.new("RGB", (cols * cell_w, rows * (cell_h + pad)), "white")
    dr = ImageDraw.Draw(sheet)
    for i, (im, lab) in enumerate(zip(ims, labels)):
        r, c = divmod(i, cols)
        x, y = c * cell_w, r * (cell_h + pad)
        dr.text((x + 6, y + 6), lab, fill=(200, 0, 0))
        sheet.paste(im.resize((cell_w, cell_h), Image.LANCZOS), (x, y + pad))
    sheet.save(out)
    print(f"[联络表] → {out}  {sheet.size}")


def main() -> int:
    src = mc.WORK_DIR / "base_frames"
    paths = sorted(src.glob("*.png"), key=lambda p: int(p.stem.replace("t", "")))
    labels = [p.stem.replace("t", "") + "s" for p in paths]
    contact_sheet(paths, labels, mc.WORK_DIR / "base_sheet.png", cols=3, cell_w=600)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
