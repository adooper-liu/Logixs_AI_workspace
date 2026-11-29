# -*- coding: utf-8 -*-
"""校验：工具产出的 MP4 vs 已验证交付的 MP4（逐帧像素比对）。

用法：python 脚本/selftest_render.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

TOOL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOL))
from melodyvideo.utils import resolve_tool  # noqa: E402

XUEHUA = Path(r"D:\Logixs_AI_workspace\projects\XuehuaMelodyVideo")
NEW = TOOL / "产出" / "雪花回归" / "雪花带来冬天的梦（新教材）_旋律线页_动态版.mp4"
OLD = XUEHUA / "产出" / "雪花带来冬天的梦_旋律线页_动态版.mp4"
TIMES = [22.0, 24.5, 28.0, 32.0, 36.0, 40.0, 44.0, 48.0, 52.0, 56.0]


def probe(path: Path) -> dict:
    out = subprocess.run(
        [resolve_tool("ffprobe"), "-v", "error", "-print_format", "json",
         "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    return json.loads(out.stdout or "{}")


def grab(video: Path, t: float, dst: Path) -> Image.Image:
    subprocess.run(
        [resolve_tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
         "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", str(dst)],
        check=True)
    return Image.open(dst).convert("RGB")


def main() -> int:
    if not NEW.is_file():
        print("工具产物不存在，先跑 build")
        return 1
    for name, path in (("新产物", NEW), ("已交付", OLD)):
        if not path.is_file():
            print(f"{name} 缺失：{path}")
            continue
        p = probe(path)
        v = next((s for s in p.get("streams", []) if s.get("codec_type") == "video"), {})
        a = next((s for s in p.get("streams", []) if s.get("codec_type") == "audio"), {})
        print(f"\n=== {name} ===")
        print(f"  文件 {path.stat().st_size / 1048576:.2f} MB")
        print(f"  视频 {v.get('codec_name')} {v.get('width')}x{v.get('height')} "
              f"{v.get('r_frame_rate')} profile={v.get('profile')} "
              f"pix={v.get('pix_fmt')}")
        print(f"  音频 {a.get('codec_name')} {a.get('sample_rate')}Hz "
              f"bitrate={a.get('bit_rate')}")
        print(f"  时长 {p.get('format', {}).get('duration')}s")

    print("\n=== 逐帧像素比对（H.264 压缩下平均差应在 2~3/255 内）===")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for t in TIMES:
            a = grab(NEW, t, td / "a.png")
            b = grab(OLD, t, td / "b.png")
            if a.size != b.size:
                print(f"  t={t:5.1f}s  尺寸不同 {a.size} vs {b.size}")
                continue
            d = np.asarray(a, dtype=np.int16) - np.asarray(b, dtype=np.int16)
            diff = float(np.abs(d).mean())
            big = float((np.abs(d).max(axis=2) > 40).mean() * 100)
            print(f"  t={t:5.1f}s  平均差 {diff:5.2f}/255  显著不同像素 {big:5.2f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
