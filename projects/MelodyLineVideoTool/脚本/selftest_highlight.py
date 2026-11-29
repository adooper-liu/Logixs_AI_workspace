# -*- coding: utf-8 -*-
"""校验：抽帧看高亮是否落在正确的音符/歌词上。

做法：从工具产出的时间轴里取若干个音，算出它在视频里的坐标，
按那个音的时刻抽帧并裁剪，拼成一张对照图。
用法：python 脚本/selftest_highlight.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

TOOL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOL))
from melodyvideo.utils import read_json, resolve_tool  # noqa: E402

OUT = TOOL / "产出" / "雪花回归"
TL = OUT / "work" / "timeline.json"
VIDEO = OUT / "雪花带来冬天的梦（新教材）_旋律线页_动态版.mp4"


def main() -> int:
    al = read_json(TL)
    notes = al["notes"]
    # 取每行中间的一个音
    picks = []
    for row in (1, 2, 3, 4):
        rn = [n for n in notes if n["row"] == row]
        picks.append(rn[len(rn) // 2])

    # 坐标换算（与 render.Geometry 一致）
    slide_w, slide_h = 33.87, 19.05
    sx, sy, sw, sh = 4.777, 3.604, 25.155, 13.18
    iw, ih = 2825, 1484
    vw, vh = 1920, 1080

    def to_video(px, py):
        cx = sx + px / iw * sw
        cy = sy + py / ih * sh
        return cx / slide_w * vw, cy / slide_h * vh

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        tiles = []
        for n in picks:
            t = n["t_start"] + 0.05
            dst = td / f"n{n['idx']}.png"
            subprocess.run(
                [resolve_tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
                 "-ss", f"{t:.3f}", "-i", str(VIDEO), "-frames:v", "1", str(dst)],
                check=True)
            im = Image.open(dst).convert("RGB")
            vx, vy = to_video(n["cx"], n["cy"])
            x0 = int(vx - 150)
            y0 = int(vy - 100)
            crop = im.crop((max(0, x0), max(0, y0), x0 + 300, y0 + 200))
            crop = crop.resize((600, 400), Image.LANCZOS)
            dr = ImageDraw.Draw(crop)
            dr.text((6, 6), f"row{n['row']} #{n['idx']} {n['name']} "
                            f"t={n['t_start']:.2f}s", fill=(255, 0, 255))
            tiles.append(crop)
        cols = 2
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (600 * cols, 400 * rows), (255, 255, 255))
        for i, tile in enumerate(tiles):
            sheet.paste(tile, ((i % cols) * 600, (i // cols) * 400))
        dst = TOOL / "产出" / "work" / "highlight_check.png"
        sheet.save(dst)
        print(f"→ {dst}")
        for n in picks:
            print(f"   行{n['row']} #{n['idx']} {n['name']} t={n['t_start']:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
