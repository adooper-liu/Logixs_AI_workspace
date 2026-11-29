# -*- coding: utf-8 -*-
"""s10：用"逐音峰值归一化"打分重做对位，区分人声与伴奏。

问题
----
旧指标 = (命中能量) / (该区间总能量)。分母在**稀疏的器乐前奏**里很小，
所以锁到前奏的解得分反而不低 → 把伴奏误当成了演唱。

新指标
------
对每个音 i：
    hit_i  = 该音高在"预期时刻窗口"内的平均能量
    peak_i = 该音高在**全曲任意等长窗口**里的最大平均能量
    score  = mean_i(hit_i / peak_i)
正确对位时，演唱处就是该音高最响的地方 → hit_i/peak_i 接近 1；
锁到伴奏区则普遍偏低（人声比伴奏响）。

同时输出逐音曲线，便于人工看是"整体贴合"还是"一半贴合"。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
from s04_template_align import build_notes, log_spectrogram, pitch_energy, STFT_HOP  # noqa: E402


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

    # ---- 预计算 peak_i：每音高在全曲任意等长窗口的最大平均能量 ----
    peak = np.zeros(len(notes), dtype=np.float32)
    for i, n in enumerate(notes):
        L = max(1, int(round(n["beats"] * 60.0 / 96.0 * fps)))
        run = (cs[i, L:] - cs[i, :-L]) / L
        peak[i] = float(run.max())
    print(f"[s10] 音频 {dur:.1f}s  音符 {len(notes)}  "
          f"peak 中位 {np.median(peak):.3f}")

    def evaluate(t0s: np.ndarray, tempo: float):
        """给定 tempo，返回所有 t0 的 (新分数, 旧分数, hit, 窗口)"""
        spb = 60.0 / tempo
        s = np.clip(np.round((t0s[:, None] + beats[None, :] * spb) * fps).astype(int),
                    0, nf - 1)
        e = np.clip(np.round((t0s[:, None] + ends_b[None, :] * spb) * fps).astype(int),
                    1, nf)
        L = np.maximum(e - s, 1)
        hit = (cs[np.arange(len(notes))[None, :], e] -
               cs[np.arange(len(notes))[None, :], s]) / L
        new = np.mean(hit / peak[None, :], axis=1)
        den = tot[e[:, -1]] - tot[s[:, 0]]
        old = np.sum(hit, axis=1) / np.maximum(den, 1e-6)
        return new, old, s, e

    # ---- 搜索 ----
    results = []
    for tempo in np.arange(35.0, 150.0, 0.5):
        t0s = np.arange(0.0, min(40.0, dur - 5), 0.05)
        new, old, s, e = evaluate(t0s, tempo)
        for i in range(len(t0s)):
            if e[i, -1] >= nf or s[i, 0] < 0:
                continue
            results.append((float(new[i]), float(old[i]), float(t0s[i]), tempo))
    results.sort(reverse=True)
    print("\n[s10] 新指标 Top 15：")
    for nv, ov, t0, tp in results[:15]:
        print(f"  新 {nv:.3f}  旧 {ov:.4f}  t0={t0:6.2f}s  tempo={tp:5.1f} BPM  "
              f"覆盖 {t0:.1f}~{t0 + total_beats * 60 / tp:.1f}s")
    print("\n[s10] 旧指标 Top 5（对照）：")
    for nv, ov, t0, tp in sorted(results, key=lambda r: -r[1])[:5]:
        print(f"  新 {nv:.3f}  旧 {ov:.4f}  t0={t0:6.2f}s  tempo={tp:5.1f} BPM")

    # ---- 逐音曲线对比 ----
    def profile(t0: float, tempo: float) -> np.ndarray:
        _, _, s, e = evaluate(np.array([t0]), tempo)
        L = np.maximum(e[0] - s[0], 1)
        hit = (cs[np.arange(len(notes)), e[0]] - cs[np.arange(len(notes)), s[0]]) / L
        return hit / peak

    for label, (t0, tp) in (("旧解 A", (3.65, 96.0)),
                            ("新解 B", (results[0][2], results[0][3]))):
        p = profile(t0, tp)
        print(f"\n[s10] 逐音曲线 {label}  t0={t0:.2f}s tempo={tp:.1f}BPM")
        for r in (1, 2, 3, 4):
            rp = [p[i] for i, n in enumerate(notes) if n["row"] == r]
            print(f"   行{r}: 均值 {np.mean(rp):.3f}  最低 {np.min(rp):.3f}  "
                  f"最高 {np.max(rp):.3f}")
        print("   " + "".join("▁▂▃▄▅▆▇█"[min(7, int(v * 8))] for v in p))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
