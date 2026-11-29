# -*- coding: utf-8 -*-
"""画一张频谱图并叠加对齐得到的音符时刻，用来肉眼验收对位是否正确。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402


def main() -> int:
    tl = mc.read_json(mc.WORK_DIR / "timeline.json")
    notes = tl["notes"]
    wav = mc.WORK_DIR / "voice_44k.wav"
    x = mc.read_wav_mono(wav)
    dur = len(x) / mc.SAMPLE_RATE

    WIN, HOP = 2048, 512
    F = 1 + max(0, (len(x) - WIN) // HOP)
    idx = np.arange(F) * HOP
    frames = np.lib.stride_tricks.sliding_window_view(x, WIN)[idx]
    frames = (frames - frames.mean(axis=1, keepdims=True)).astype(np.float32)
    frames *= np.hanning(WIN).astype(np.float32)
    spec = np.abs(np.fft.rfft(frames, axis=1))
    freqs = np.fft.rfftfreq(WIN, 1.0 / mc.SAMPLE_RATE)
    band = freqs <= 4000
    spec = spec[:, band]
    fb = freqs[band]
    logspec = np.log1p(spec / (np.median(spec) + 1e-12))

    W, H = 1900, 700
    img = Image.new("RGB", (W, H), "white")
    px = logspec.T  # (freq, time)
    # 频率轴取对数，只画 80-4000Hz
    lo, hi = np.log(80), np.log(4000)
    ylo, yhi = int(np.searchsorted(fb, 80)), int(np.searchsorted(fb, 4000))
    px = px[ylo:yhi]
    fb2 = fb[ylo:yhi]
    pxs = Image.fromarray((np.clip(px, 0, 4) / 4 * 255).astype(np.uint8)[::-1])
    pxs = pxs.resize((W, H - 50), Image.BILINEAR)
    img.paste(pxs, (0, 0))
    dr = ImageDraw.Draw(img)

    def x_of(t):
        return int(t / dur * W)

    # 音符起止标记（按行用不同颜色）
    colors = {1: (255, 60, 60), 2: (60, 255, 60), 3: (80, 160, 255), 4: (255, 220, 60)}
    for n in notes:
        c = colors[n["row"]]
        x1 = x_of(n["t_start"])
        dr.line([(x1, 0), (x1, H - 50)], fill=c, width=1)

    # 频率刻度
    for f in (100, 200, 400, 800, 1600, 3200):
        yy = int((np.log(4000) - np.log(f)) / (hi - lo) * (H - 50))
        dr.line([(0, yy), (W, yy)], fill=(90, 90, 90))
        dr.text((4, yy - 12), f"{f}Hz", fill=(255, 255, 255))
    for s in range(0, int(dur) + 1, 10):
        dr.text((x_of(s) + 2, H - 44), f"{s}s", fill=(0, 0, 0))
    out = mc.WORK_DIR / "align_check.png"
    img.save(out)
    print(f"[图] → {out}  （红=行1 绿=行2 蓝=行3 黄=行4 的音符起点）")
    print(f"[图] t0={tl['t0']:.2f}s tempo={tl['tempo']:.1f}BPM "
          f"最后音符 {notes[-1]['t_end']:.1f}s / 音频 {dur:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
