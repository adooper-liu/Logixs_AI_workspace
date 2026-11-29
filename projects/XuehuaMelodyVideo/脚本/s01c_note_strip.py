# -*- coding: utf-8 -*-
"""把每行检出的音符裁成带编号的特写条，用于人工核对（读谱 vs 检测）。

产出：产出/score/strip_row{N}.png
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402


def main() -> int:
    rows = mc.read_json(mc.WORK_DIR / "score_components.json")
    src = Image.open(mc.SCORE_DIR / "score_raw.png").convert("RGB")
    out_dir = mc.SCORE_DIR / "strips"
    out_dir.mkdir(parents=True, exist_ok=True)

    for r in rows:
        notes = r["notes"]
        if not notes:
            continue
        cw, ch = 78, 96
        cols = 13
        n = len(notes)
        rws = (n + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cw, rws * ch), "white")
        dr = ImageDraw.Draw(sheet)
        for i, nt in enumerate(notes):
            rr, cc = divmod(i, cols)
            x0, y0 = cc * cw, rr * ch
            pad = 12
            crop = src.crop((nt["x"] - pad, nt["y"] - pad,
                             nt["x"] + nt["w"] + pad, nt["y"] + nt["h"] + pad))
            crop = crop.resize((cw - 16, ch - 30), Image.LANCZOS)
            sheet.paste(crop, (x0 + 8, y0 + 24))
            dr.text((x0 + 6, y0 + 6), f"#{i} {nt['w']}x{nt['h']}", fill=(200, 0, 0))
        p = out_dir / f"strip_row{r['row']}.png"
        sheet.save(p)
        print(f"行{r['row']}: {n} 个音符 → {p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
