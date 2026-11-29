# -*- coding: utf-8 -*-
"""s12：精修演唱段对位，并排查后半段是否存在第二遍演唱。

用"逐音贴合率"（r_i>0.6 的音符占比）做判据：
伴奏前奏同样在弹旋律，但每个音不会落在该音高最响的位置，贴合率上不去。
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
    peak = np.zeros(len(notes), dtype=np.float32)
    for i, n in enumerate(notes):
        L = max(1, int(round(n["beats"] * 60.0 / 96.0 * fps)))
        peak[i] = float(((cs[i, L:] - cs[i, :-L]) / L).max())
    N = np.arange(len(notes))

    def score(t0: float, tempo: float):
        spb = 60.0 / tempo
        s = np.clip(np.round((t0 + beats * spb) * fps).astype(int), 0, nf - 1)
        e = np.clip(np.round((t0 + ends_b * spb) * fps).astype(int), 1, nf)
        if e[-1] >= nf:
            return None
        L = np.maximum(e - s, 1)
        hit = (cs[N, e] - cs[N, s]) / L
        r = hit / peak
        return r

    # ---- 1) 精修演唱段（t0 ∈ [20,24], tempo ∈ [88,100]）----
    print("[s12] 精修演唱段：")
    best = (-1, 0, 0, None)
    for tempo in np.arange(88.0, 100.01, 0.25):
        for t0 in np.arange(20.0, 24.01, 0.05):
            r = score(t0, tempo)
            if r is None:
                continue
            rate = float((r > 0.6).mean())
            if rate > best[0]:
                best = (rate, float(t0), float(tempo), r)
    rate, t0, tp, r = best
    print(f"  最佳：t0={t0:.2f}s  tempo={tp:.2f} BPM  贴合率 {rate:.2%}  "
          f"覆盖 {t0:.2f}~{t0 + total_beats * 60 / tp:.2f}s")
    print("  逐音：" + "".join(LEVELS[max(0, min(7, int(v * 8)))] for v in r))
    for row in (1, 2, 3, 4):
        rp = [r[i] for i, n in enumerate(notes) if n["row"] == row]
        print(f"    行{row}: 贴合率 {float((np.array(rp) > 0.6).mean()):.0%}  "
              f"均值 {np.mean(rp):.3f}")

    # ---- 2) 后半段有没有第二遍演唱 ----
    print("\n[s12] 后半段搜索（t0 ∈ [40,72]）：")
    res = []
    for tempo in np.arange(40.0, 150.0, 0.5):
        for t0 in np.arange(40.0, 72.01, 0.1):
            rr = score(t0, tempo)
            if rr is None:
                continue
            res.append((float((rr > 0.6).mean()), float(t0), tempo))
    res.sort(reverse=True)
    for a, t0, tp in res[:10]:
        print(f"  贴合率 {a:.2%}  t0={t0:6.2f}s  tempo={tp:5.1f} BPM  "
              f"覆盖 {t0:.1f}~{t0 + total_beats * 60 / tp:.1f}s")

    # ---- 3) 整段按"是否存在半段重复"再查一次：把模板只取后 1/2 看 ----
    print("\n[s12] 半模板（后 2 行）单独搜，看后半段是否也在唱旋律：")
    half = [n for n in notes if n["row"] >= 3]
    hbeats = np.array(cum[:-1])[50:] - cum[50]
    hends = np.array(cum[1:])[50:] - cum[50]
    hE = E[50:]
    hcs = np.concatenate([np.zeros((len(half), 1), dtype=np.float32),
                          np.cumsum(hE, axis=1)], axis=1)
    hpeak = np.zeros(len(half), dtype=np.float32)
    for i, n in enumerate(half):
        L = max(1, int(round(n["beats"] * 60.0 / 96.0 * fps)))
        hpeak[i] = float(((hcs[i, L:] - hcs[i, :-L]) / L).max())
    HN = np.arange(len(half))
    hres = []
    for tempo in np.arange(60.0, 150.0, 0.5):
        spb = 60.0 / tempo
        for t0 in np.arange(35.0, 72.0, 0.1):
            s = np.clip(np.round((t0 + hbeats * spb) * fps).astype(int), 0, nf - 1)
            e = np.clip(np.round((t0 + hends * spb) * fps).astype(int), 1, nf)
            if e[-1] >= nf:
                continue
            L = np.maximum(e - s, 1)
            hit = (hcs[HN, e] - hcs[HN, s]) / L
            rr = hit / hpeak
            hres.append((float((rr > 0.6).mean()), float(t0), tempo))
    hres.sort(reverse=True)
    for a, t0, tp in hres[:8]:
        print(f"  半模板贴合率 {a:.2%}  t0={t0:6.2f}s  tempo={tp:5.1f} BPM")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
