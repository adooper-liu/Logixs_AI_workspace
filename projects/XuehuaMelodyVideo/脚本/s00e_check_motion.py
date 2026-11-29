# -*- coding: utf-8 -*-
"""检查基线视频里画面是否真的在动：抽多帧做像素差异比对。"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

TIMES = [0.2, 1, 2, 3, 4, 5, 8, 12, 16, 20, 30, 50, 80, 120, 200]


def main() -> int:
    vid = mc.WORK_DIR / "baseline_slide8.mp4"
    tmp = mc.WORK_DIR / "motion_check"
    tmp.mkdir(parents=True, exist_ok=True)
    frames = []
    for t in TIMES:
        p = tmp / f"f{t}.png"
        subprocess.run([
            mc.resolve_tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
            "-ss", str(t), "-i", str(vid), "-frames:v", "1", str(p),
        ], check=False)
        frames.append((t, p))

    ref = None
    print("时刻(s)  相对首帧的平均像素差  变化像素占比")
    for t, p in frames:
        if not p.is_file():
            print(f"{t:>6}  (抽帧失败)")
            continue
        a = np.asarray(Image.open(p).convert("L"), dtype=np.float32)
        if ref is None:
            ref = a
            print(f"{t:>6}  ---(基准)---")
            continue
        diff = np.abs(a - ref)
        print(f"{t:>6}  {diff.mean():>10.3f}  {float((diff > 8).mean()):>10.3%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
