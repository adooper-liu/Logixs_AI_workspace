# -*- coding: utf-8 -*-
"""用长度无关指标，在 40-77s 区间单独搜索 (起点, 速度)，判断后半段是不是同一旋律。"""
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
    prefix = np.concatenate([np.zeros((len(notes), 1), dtype=np.float32),
                             np.cumsum(energies, axis=1)], axis=1)
    tot = np.concatenate([[0.0], np.cumsum(lm.sum(axis=1).astype(np.float32))])
    idx = np.arange(len(notes))
    beats = np.array(cum[:-1])
    ends_b = np.array(cum[1:])

    best = (-1, 0, 0)
    for tempo in np.arange(30.0, 135.0, 0.5):
        spb = 60.0 / tempo
        for t0 in np.arange(38.0, 48.0, 0.1):
            starts = (t0 + beats * spb) * fps
            ends = (t0 + ends_b * spb) * fps
            if ends[-1] >= len(lm) or starts[0] < 0:
                continue
            s = np.clip(np.round(starts).astype(int), 0, len(lm) - 1)
            e = np.clip(np.round(ends).astype(int), 1, len(lm))
            num = float(np.sum(prefix[idx, e] - prefix[idx, s]))
            den = float(tot[e[-1]] - tot[s[0]])
            if den <= 1e-6:
                continue
            sc = num / den
            if sc > best[0]:
                best = (sc, float(t0), float(tempo))
    print(f"后半段最佳：得分 {best[0]:.4f}  起点 {best[1]:.2f}s  速度 {best[2]:.1f} BPM"
          f"  → 结束 {best[1] + cum[-1] * 60 / best[2]:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
