# -*- coding: utf-8 -*-
"""s14：打印逐音贴合率明细，定位仍然对不上的音。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
from s04_template_align import build_notes, log_spectrogram, pitch_energy, STFT_HOP  # noqa: E402


def main() -> int:
    tl = mc.read_json(mc.WORK_DIR / "timeline.json")
    notes = tl["notes"]
    x = mc.read_wav_mono(mc.WORK_DIR / "voice_44k.wav")
    lm, freqs = log_spectrogram(x)
    fps = mc.SAMPLE_RATE / STFT_HOP
    nf = len(lm)

    E = np.stack([pitch_energy(lm, freqs, n["midi"]) for n in notes]).astype(np.float32)
    cs = np.concatenate([np.zeros((len(notes), 1), dtype=np.float32),
                         np.cumsum(E, axis=1)], axis=1)
    peak = np.zeros(len(notes), dtype=np.float32)
    for i, n in enumerate(notes):
        L = max(1, int(round(n["beats"] * 60.0 / 96.0 * fps)))
        peak[i] = float(((cs[i, L:] - cs[i, :-L]) / L).max())
    N = np.arange(len(notes))

    s = np.clip(np.round(np.array([n["t_start"] for n in notes]) * fps).astype(int), 0, nf - 1)
    e = np.clip(np.round(np.array([n["t_end"] for n in notes]) * fps).astype(int), 1, nf)
    L = np.maximum(e - s, 1)
    r = ((cs[N, e] - cs[N, s]) / L) / peak

    print(f"[s14] 整体贴合率 {float((r > 0.6).mean()):.2%}\n")
    print(f"{'#':>3} {'行':>2} {'音':>4} {'拍':>4} {'起(秒)':>8} {'贴合r':>7}")
    for i, n in enumerate(notes):
        flag = "  <<<" if r[i] <= 0.6 else ""
        if r[i] <= 0.6:
            print(f"{n['idx']:>3} {n['row']:>2} {n['name']:>4} {n['beats']:>4.2f} "
                  f"{n['t_start']:>8.3f} {r[i]:>7.3f}{flag}")
    print("\n[s14] 不贴合的音按行分布：")
    for row in (1, 2, 3, 4):
        sel = [i for i, n in enumerate(notes) if n["row"] == row]
        bad = [i for i in sel if r[i] <= 0.6]
        print(f"  行{row}: {len(bad)}/{len(sel)} 个不贴合  "
              f"索引 {[notes[i]['idx'] for i in bad]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
