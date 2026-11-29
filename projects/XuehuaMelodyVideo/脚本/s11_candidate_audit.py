# -*- coding: utf-8 -*-
"""s11：候选对位的逐音体检 + 贴合率排名。

指标
----
对每个音 i： r_i = (该音高在预期时刻的平均能量) / (该音高在全曲任意
等长窗口的最大平均能量)
    r_i ≈ 1  → 这个音恰好落在该音高最响的地方
正确对位 ⇒ 绝大多数 r_i 接近 1；
错位到伴奏区 ⇒ 系统性偏低。

"贴合率" = r_i > 0.6 的音符占比，是比均值更抗噪的判据。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
from s04_template_align import build_notes, log_spectrogram, pitch_energy, STFT_HOP  # noqa: E402

LEVELS = "▁▂▃▄▅▆▇█"


def main() -> int:
    notes = build_notes()
    cum = [0.0]
    for n in notes:
        cum.append(cum[-1] + n["beats"])
    for i, n in enumerate(notes):
        if n["dash_after"]:
            cum[i + 1] += n["dash_after"]
    beats = np.array(cum[:-1])
    ends_b = np.array(cum[1:])
    total_beats = cum[-1]

    x = mc.read_wav_mono(mc.WORK_DIR / "voice_44k.wav")
    lm, freqs = log_spectrogram(x)
    fps = mc.SAMPLE_RATE / STFT_HOP
    nf = len(lm)
    dur = len(x) / mc.SAMPLE_RATE

    E = np.stack([pitch_energy(lm, freqs, n["midi"]) for n in notes]).astype(np.float32)
    cs = np.concatenate([np.zeros((len(notes), 1), dtype=np.float32),
                         np.cumsum(E, axis=1)], axis=1)
    tot = np.concatenate([[0.0], np.cumsum(lm.sum(axis=1).astype(np.float32))])

    peak = np.zeros(len(notes), dtype=np.float32)
    for i, n in enumerate(notes):
        L = max(1, int(round(n["beats"] * 60.0 / 96.0 * fps)))
        peak[i] = float(((cs[i, L:] - cs[i, :-L]) / L).max())

    N = np.arange(len(notes))

    def profile(t0: float, tempo: float):
        spb = 60.0 / tempo
        s = np.clip(np.round((t0 + beats * spb) * fps).astype(int), 0, nf - 1)
        e = np.clip(np.round((t0 + ends_b * spb) * fps).astype(int), 1, nf)
        L = np.maximum(e - s, 1)
        hit = (cs[N, e] - cs[N, s]) / L
        r = hit / peak
        den = float(tot[e[-1]] - tot[s[0]])
        old = float(np.sum(cs[N, e] - cs[N, s]) / max(den, 1e-9))
        return r, old

    cands = [
        ("旧解 A（怀疑锁到伴奏）", 3.65, 96.0),
        ("假设 B（前奏内起唱）", 22.05, 93.5),
        ("假设 C（21s 起·慢速）", 19.50, 75.5),
        ("假设 D（后半段·快速）", 39.50, 128.5),
    ]
    print("[s11] 候选对位体检：")
    print(f"{'候选':>22} {'均值':>6} {'贴合率>0.6':>11} {'旧指标':>9}")
    for name, t0, tp in cands:
        r, old = profile(t0, tp)
        print(f"{name:>22} {r.mean():6.3f} {float((r > 0.6).mean()):11.2%} {old:9.4f}")
        print("   " + "".join(LEVELS[max(0, min(7, int(v * 8)))] for v in r))

    # ---- 在 t0∈[15,30] 内按"贴合率"重新排名 ----
    print("\n[s11] t0∈[15,30] 按贴合率排名 Top 15：")
    res = []
    for tempo in np.arange(35.0, 150.0, 0.5):
        spb = 60.0 / tempo
        for t0 in np.arange(15.0, 30.01, 0.05):
            s = np.clip(np.round((t0 + beats * spb) * fps).astype(int), 0, nf - 1)
            e = np.clip(np.round((t0 + ends_b * spb) * fps).astype(int), 1, nf)
            if e[-1] >= nf:
                continue
            L = np.maximum(e - s, 1)
            hit = (cs[N, e] - cs[N, s]) / L
            r = hit / peak
            res.append((float((r > 0.6).mean()), float(r.mean()), float(t0), tempo))
    res.sort(reverse=True)
    for a, b, t0, tp in res[:15]:
        print(f"  贴合率 {a:.2%}  均值 {b:.3f}  t0={t0:6.2f}s  tempo={tp:5.1f} BPM  "
              f"覆盖 {t0:.1f}~{t0 + total_beats * 60 / tp:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
