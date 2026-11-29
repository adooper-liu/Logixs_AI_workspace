# -*- coding: utf-8 -*-
"""s13：查清 58.6~77.4s 是什么（第二遍？伴奏？静音？）"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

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
    peak = np.zeros(len(notes), dtype=np.float32)
    for i, n in enumerate(notes):
        L = max(1, int(round(n["beats"] * 60.0 / 96.0 * fps)))
        peak[i] = float(((cs[i, L:] - cs[i, :-L]) / L).max())
    N = np.arange(len(notes))

    def run_score(sub_cs, sub_peak, sub_beats, sub_ends, t0, tempo):
        spb = 60.0 / tempo
        s = np.clip(np.round((t0 + sub_beats * spb) * fps).astype(int), 0, nf - 1)
        e = np.clip(np.round((t0 + sub_ends * spb) * fps).astype(int), 1, nf)
        if e[-1] >= nf:
            return None
        L = np.maximum(e - s, 1)
        hit = (sub_cs[np.arange(len(sub_beats)), e] - sub_cs[np.arange(len(sub_beats)), s]) / L
        rr = hit / sub_peak
        return float((rr > 0.6).mean()), float(rr.mean())

    # ---- 全模板：t0 ∈ [55,72]，速度放宽到 200 ----
    print("[s13] 全模板 t0∈[55,72]，tempo∈[40,200]：")
    res = []
    for tempo in np.arange(40.0, 200.0, 0.5):
        for t0 in np.arange(55.0, 72.01, 0.1):
            r = run_score(cs, peak, beats, ends_b, t0, tempo)
            if r:
                res.append((r[0], r[1], t0, tempo))
    res.sort(reverse=True)
    for a, b, t0, tp in res[:6]:
        print(f"  贴合率 {a:.2%}  均值 {b:.3f}  t0={t0:6.2f}s  tempo={tp:5.1f} BPM  "
              f"覆盖 {t0:.1f}~{t0 + total_beats * 60 / tp:.1f}s")

    # ---- 半模板（后两行 = 24 音）----
    idx = [i for i, n in enumerate(notes) if n["row"] >= 3]
    hcs = np.concatenate([np.zeros((len(idx), 1), dtype=np.float32),
                          np.cumsum(E[idx], axis=1)], axis=1)
    hpeak = np.zeros(len(idx), dtype=np.float32)
    for j, i in enumerate(idx):
        L = max(1, int(round(notes[i]["beats"] * 60.0 / 96.0 * fps)))
        hpeak[j] = float(((hcs[j, L:] - hcs[j, :-L]) / L).max())
    hbeats = beats[idx] - beats[idx][0]
    hends = ends_b[idx] - beats[idx][0]
    print("\n[s13] 半模板（行3+行4）t0∈[35,72]，tempo∈[40,200]：")
    hres = []
    for tempo in np.arange(40.0, 200.0, 0.5):
        for t0 in np.arange(35.0, 72.01, 0.1):
            r = run_score(hcs, hpeak, hbeats, hends, t0, tempo)
            if r:
                hres.append((r[0], r[1], t0, tempo))
    hres.sort(reverse=True)
    for a, b, t0, tp in hres[:8]:
        print(f"  贴合率 {a:.2%}  均值 {b:.3f}  t0={t0:6.2f}s  tempo={tp:5.1f} BPM")

    # ---- 58~78s 的频谱放大图 ----
    show = (freqs >= 80) & (freqs <= 4000)
    spec = np.log1p(lm[:, show] / (np.median(lm) + 1e-12))
    t0f = 54.0
    f0 = int(t0f * fps)
    seg = spec[f0:]
    edges = np.geomspace(80, 4000, 220)
    cols = []
    for i in range(len(edges) - 1):
        m = (freqs[show] >= edges[i]) & (freqs[show] < edges[i + 1])
        cols.append(seg[:, m].max(axis=1) if m.any() else np.zeros(seg.shape[0]))
    seg2 = np.stack(cols, axis=1)
    img = np.clip(seg2 / (np.percentile(seg2, 99.5) + 1e-9) * 255, 0, 255).astype(np.uint8)
    W, H = 1700, 420
    canvas = Image.fromarray(img, "L").convert("RGB").resize((W, H))
    d = ImageDraw.Draw(canvas)
    sx = W / (dur - t0f)
    for t in (58.58, 70.0, 77.4):
        d.line([((t - t0f) * sx, 0), ((t - t0f) * sx, H)], fill=(255, 60, 60), width=2)
        d.text(((t - t0f) * sx + 3, 4), f"{t}s", fill=(255, 140, 140))
    # 演唱段音符起点
    spb = 60.0 / 93.5
    for n in notes:
        b = float(np.interp(n["idx"], np.arange(len(beats)), beats))
        tt = 22.0 + b * spb
        if tt < t0f:
            continue
        d.line([((tt - t0f) * sx, 0), ((tt - t0f) * sx, H)], fill=(120, 255, 120), width=1)
    p = mc.WORK_DIR / "s13_tail_spectrum.png"
    canvas.save(p)
    print(f"\n[s13] 尾部频谱图 → {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
