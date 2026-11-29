# -*- coding: utf-8 -*-
"""s08：诊断演唱真正进入的时刻，并重做对位。

怀疑：之前的 (t0=3.65s, tempo=96) 锁到了**器乐前奏**而不是人声
（伴奏同调，音高模板分不出来）。

做法：
  1) 画整段频谱总览，人工看人声从哪进入
  2) 把 (t0, tempo) 搜索限制到 t0 ∈ [15,30] 重新搜，看解出什么
  3) 两种假设下的得分对比
  4) 计算"人声存在度"参考量：自相关谐波性（HNR），人声持续音高、
     HNR 高且平稳；打击乐器 HNR 高但衰减快
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
from s04_template_align import (  # noqa: E402
    build_notes, log_spectrogram, pitch_energy, STFT_HOP,
)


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
    n_frames = len(lm)
    dur = len(x) / mc.SAMPLE_RATE
    print(f"[s08] 音频 {dur:.1f}s  频谱帧 {n_frames}")

    energies = np.stack([pitch_energy(lm, freqs, n["midi"]) for n in notes])
    prefix = np.concatenate([np.zeros((len(notes), 1), dtype=np.float32),
                             np.cumsum(energies, axis=1)], axis=1)
    tot = np.concatenate([[0.0], np.cumsum(lm.sum(axis=1).astype(np.float32))])
    idx = np.arange(len(notes))

    def score(t0: float, tempo: float) -> float:
        spb = 60.0 / tempo
        starts = (t0 + beats * spb) * fps
        ends = (t0 + ends_b * spb) * fps
        if ends[-1] >= n_frames or starts[0] < 0:
            return -1.0
        s = np.clip(np.round(starts).astype(int), 0, n_frames - 1)
        e = np.clip(np.round(ends).astype(int), 1, n_frames)
        num = float(np.sum(prefix[idx, e] - prefix[idx, s]))
        den = float(tot[e[-1]] - tot[s[0]])
        return num / den if den > 1e-6 else -1.0

    # --- 假设 A：演唱从 3.65s 起（当前解）---
    print("\n[s08] 假设 A：t0∈[0,6]")
    bestA = (-1, 0, 0)
    for tp in np.arange(35.0, 135.0, 0.5):
        for t0 in np.arange(0.0, 6.01, 0.05):
            sc = score(t0, tp)
            if sc > bestA[0]:
                bestA = (sc, t0, tp)
    print(f"  最佳 {bestA[0]:.4f}  t0={bestA[1]:.2f}s  tempo={bestA[2]:.1f} BPM")

    # --- 假设 B：演唱从 ~21s 起 ---
    print("\n[s08] 假设 B：t0∈[15,30]")
    bestB = (-1, 0, 0)
    top = []
    for tp in np.arange(35.0, 150.0, 0.5):
        for t0 in np.arange(15.0, 30.01, 0.05):
            sc = score(t0, tp)
            if sc > 0:
                top.append((sc, t0, tp))
                if sc > bestB[0]:
                    bestB = (sc, t0, tp)
    top.sort(reverse=True)
    print(f"  最佳 {bestB[0]:.4f}  t0={bestB[1]:.2f}s  tempo={bestB[2]:.1f} BPM")
    print("  前 10 个候选：")
    for sc, t0, tp in top[:10]:
        print(f"    得分 {sc:.4f}  t0={t0:.2f}s  tempo={tp:.1f} BPM  "
              f"覆盖 {t0:.1f}~{t0 + total_beats * 60 / tp:.1f}s")

    # --- 频谱总览图（PIL 绘制，环境无 matplotlib）---
    from PIL import Image, ImageDraw

    show = (freqs >= 80) & (freqs <= 4000)
    spec = np.log1p(lm[:, show] / (np.median(lm) + 1e-12))
    f_lo, f_hi = 80.0, 4000.0
    edges = np.geomspace(f_lo, f_hi, 260)
    cols = []
    for i in range(len(edges) - 1):
        m = (freqs[show] >= edges[i]) & (freqs[show] < edges[i + 1])
        cols.append(spec[:, m].max(axis=1) if m.any() else np.zeros(spec.shape[0]))
    spec2 = np.stack(cols, axis=1)
    vmax = np.percentile(spec2, 99.5)
    img = np.clip(spec2 / vmax * 255, 0, 255).astype(np.uint8)
    canvas = Image.fromarray(img, "L").convert("RGB").resize((1900, 520))
    d = ImageDraw.Draw(canvas)
    t_axis = np.arange(n_frames) * STFT_HOP / mc.SAMPLE_RATE
    sx = 1900 / t_axis[-1]

    def ypx(f: float) -> float:
        return 520 * (1 - (np.log10(f) - np.log10(f_lo)) / (np.log10(f_hi) - np.log10(f_lo)))

    for t in (3.65, 21.0, 41.7, 56.6):
        d.line([(t * sx, 0), (t * sx, 520)], fill=(255, 60, 60), width=2)
        d.text((t * sx + 3, 4), f"{t}s", fill=(255, 120, 120))
    for label, (t0, tp) in (("A", (bestA[1], bestA[2])), ("B", (bestB[1], bestB[2]))):
        spb = 60.0 / tp
        col = (120, 255, 120) if label == "A" else (120, 200, 255)
        for n in notes:
            b = float(np.interp(n["idx"], np.arange(len(beats)), beats))
            tt = t0 + b * spb
            if tt > t_axis[-1]:
                continue
            d.line([(tt * sx, 0), (tt * sx, 520)], fill=col, width=1)
        d.text((6, 22 + (0 if label == "A" else 16)),
               f"{label}: t0={t0:.2f}s tempo={tp:.1f}BPM", fill=col)
    for f in (100, 200, 400, 800, 1600, 3200):
        d.line([(0, ypx(f)), (1900, ypx(f))], fill=(70, 70, 90), width=1)
        d.text((1900 - 46, ypx(f) - 12), f"{f}", fill=(120, 120, 150))
    p = mc.WORK_DIR / "s08_spectrum_overview.png"
    canvas.save(p)
    print(f"\n[s08] 总览图 → {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
