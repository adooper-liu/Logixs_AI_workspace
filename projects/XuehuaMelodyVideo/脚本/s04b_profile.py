# -*- coding: utf-8 -*-
"""检查：旋律在音频里出现几次？沿时间滑动模板打分曲线，看峰值分布。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
from s04_template_align import build_notes, log_spectrogram, pitch_energy, STFT_HOP


def main() -> int:
    notes = build_notes()
    cum = [0.0]
    for n in notes:
        cum.append(cum[-1] + n["beats"])
    for i, n in enumerate(notes):
        if n["dash_after"]:
            cum[i + 1] += n["dash_after"]

    x = mc.read_wav_mono(mc.WORK_DIR / "voice_44k.wav")
    lm, freqs = log_spectrogram(x)
    fps = mc.SAMPLE_RATE / STFT_HOP
    energies = np.stack([pitch_energy(lm, freqs, n["midi"]) for n in notes])

    W, H = 1800, 500
    img = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(img)
    ml, mr, mt, mb = 70, 30, 30, 60
    total = len(x) / mc.SAMPLE_RATE

    def x_of(t):
        return ml + (W - ml - mr) * t / total

    for tempo in (88.5, 60.0, 55.0, 45.0):
        spb = 60.0 / tempo
        starts = np.array(cum[:-1]) * spb * fps
        ends = np.array(cum[1:]) * spb * fps
        best = (-1e9, 0.0)
        prof = []
        for t0 in np.arange(0.0, total, 0.1):
            s = np.clip(np.round(starts + t0 * fps).astype(int), 0, len(lm) - 1)
            e = np.clip(np.round(ends + t0 * fps).astype(int), 1, len(lm))
            if e[-1] >= len(lm):
                continue
            val = float(np.mean(energies[np.arange(len(notes)), e]
                                - energies[np.arange(len(notes)), s]))
            prof.append((t0, val))
            if val > best[0]:
                best = (val, t0)
        prof = np.array(prof)
        base = float(np.median(prof[:, 1]))
        peak = float(prof[:, 1].max())
        # 局部极大
        locs = [i for i in range(1, len(prof) - 1)
                if prof[i, 1] > prof[i - 1, 1] and prof[i, 1] >= prof[i + 1, 1]]
        locs.sort(key=lambda i: -prof[i, 1])
        tops = ", ".join(f"{prof[i, 0]:.1f}s({prof[i, 1]:.3f})" for i in locs[:4])
        print(f"tempo={tempo:>5} BPM  峰值起点 {best[1]:>6.2f}s  峰值 {peak:.4f}  "
              f"中位 {base:.4f}  前几峰: {tops}")
        ys = mt + (H - mt - mb) * (1.0 - (prof[:, 1] - base) / max(peak - base, 1e-9))
        dr.line([(float(x_of(p[0])), float(y)) for p, y in zip(prof, ys)],
                fill=(30, 90, 210), width=2)
        dr.text((float(x_of(best[1])) - 20, float(ys.max()) - 18), f"{tempo}",
                fill=(200, 0, 0))

    for s in range(0, 81, 10):
        dr.text((x_of(s) - 8, H - 40), f"{s}s", fill=(80, 80, 80))
    out = mc.WORK_DIR / "template_profile.png"
    img.save(out)
    print(f"[图] → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
