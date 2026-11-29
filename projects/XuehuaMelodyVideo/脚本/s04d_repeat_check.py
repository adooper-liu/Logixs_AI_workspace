# -*- coding: utf-8 -*-
"""检验：音频 42-72s 是否是第一遍旋律的重复？"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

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

    for tempo in (88.5, 86.0, 90.0):
        spb = 60.0 / tempo
        starts = np.array(cum[:-1]) * spb * fps
        ends = np.array(cum[1:]) * spb * fps
        res = []
        for t0 in np.arange(0.0, 40.0, 0.25):
            s = np.clip(np.round(starts + t0 * fps).astype(int), 0, len(lm) - 1)
            e = np.clip(np.round(ends + t0 * fps).astype(int), 1, len(lm))
            if e[-1] >= len(lm):
                continue
            val = float(np.mean(energies[np.arange(len(notes)), e]
                                - energies[np.arange(len(notes)), s]))
            res.append((t0, val))
        res = np.array(res)
        base = float(np.median(res[:, 1]))
        peak = float(res[:, 1].max())
        at = float(res[int(np.argmax(res[:, 1])), 0])
        print(f"tempo {tempo}: 第一遍最佳起点 {at:.2f}s 得分 {peak:.4f}（背景 {base:.4f}）")
        if tempo == 88.5:
            # 第二遍：把起点推到 38-44s 看得分
            for t0b in (38.0, 39.0, 40.0, 41.0, 42.0, 43.0, 44.0):
                s = np.clip(np.round(starts + t0b * fps).astype(int), 0, len(lm) - 1)
                e = np.clip(np.round(ends + t0b * fps).astype(int), 1, len(lm))
                if e[-1] >= len(lm):
                    print(f"   起点 {t0b:.1f}s → 超出音频长度")
                    continue
                val = float(np.mean(energies[np.arange(len(notes)), e]
                                    - energies[np.arange(len(notes)), s]))
                print(f"   起点 {t0b:.1f}s 得分 {val:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
