# -*- coding: utf-8 -*-
"""s04f：范唱两遍的逐音对位（全局搜索 + 逐音边界精修）。

范唱把整首歌唱了两遍：
    第一遍  ~3.6s ~ 39.3s
    第二遍  ~41.7s ~ 77.3s
两遍各自独立求解 (起点, 速度)，再各自精修逐音边界，
避免"按比例换算"带来的累积漂移。

产出：产出/work/timeline.json
    notes[] 里每个音符带：
        t_start / t_end     第一遍
        p2_start / p2_end   第二遍
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
from s04_template_align import (  # noqa: E402
    build_notes, log_spectrogram, pitch_energy, REFINE_MS,
    STFT_HOP,
)


def cum_beats(notes: list[dict]) -> tuple[np.ndarray, np.ndarray, float]:
    cum = [0.0]
    for n in notes:
        cum.append(cum[-1] + n["beats"])
    # 延长线要顺延其后所有音的起点（见 s04g_single_pass.py 的说明）
    for i, n in enumerate(notes):
        if n["dash_after"]:
            for j in range(i + 1, len(notes) + 1):
                cum[j] += n["dash_after"]
    return np.array(cum[:-1]), np.array(cum[1:]), cum[-1]


def search(prefix, tot, idx, beats, ends_b, fps, n_frames,
           tempos: np.ndarray, t0s: np.ndarray):
    best = (-1.0, 0.0, 0.0)
    for tempo in tempos:
        spb = 60.0 / tempo
        for t0 in t0s:
            starts = (t0 + beats * spb) * fps
            ends = (t0 + ends_b * spb) * fps
            if ends[-1] < 5 or starts[0] < 0 or ends[-1] >= n_frames:
                continue
            s = np.clip(np.round(starts).astype(int), 0, n_frames - 1)
            e = np.clip(np.round(ends).astype(int), 1, n_frames)
            num = float(np.sum(prefix[idx, e] - prefix[idx, s]))
            den = float(tot[e[-1]] - tot[s[0]])
            if den <= 1e-6:
                continue
            sc = num / den
            if sc > best[0]:
                best = (sc, float(t0), float(tempo))
    return best


def refine(prefix, beats, t0, tempo, fps, n_frames, n_notes):
    """逐音边界精修：±REFINE_MS 窗口内找该音高能量最大的帧作为起点。"""
    spb = 60.0 / tempo
    starts = (t0 + beats * spb) * fps
    span = REFINE_MS / 1000.0 * fps
    bnd = np.round(starts).astype(int)
    for _ in range(3):
        for i in range(n_notes):
            lo = max(bnd[i - 1] + 1 if i > 0 else 0, int(bnd[i] - span))
            hi = min(int(bnd[i] + span),
                     int(bnd[i + 1]) - 1 if i + 1 < n_notes else n_frames - 1)
            if hi <= lo:
                continue
            cands = np.arange(lo, hi + 1)
            seg = prefix[i, cands + 1] - prefix[i, cands]
            bnd[i] = int(cands[int(np.argmax(seg))])
        for i in range(1, n_notes):
            if bnd[i] <= bnd[i - 1]:
                bnd[i] = bnd[i - 1] + 1
    frame_t = (np.arange(n_frames) * STFT_HOP + STFT_WIN_HALF) / mc.SAMPLE_RATE
    return bnd, frame_t


STFT_WIN_HALF = 1024.0


def main() -> int:
    mc.ensure_dirs()
    notes = build_notes()
    beats, ends_b, total_beats = cum_beats(notes)
    x = mc.read_wav_mono(mc.WORK_DIR / "voice_44k.wav")
    lm, freqs = log_spectrogram(x)
    fps = mc.SAMPLE_RATE / STFT_HOP
    n_frames = len(lm)
    print(f"[s04f] 音符 {len(notes)}  总拍 {total_beats:.2f}  频谱帧 {n_frames}")

    energies = np.stack([pitch_energy(lm, freqs, n["midi"]) for n in notes])
    prefix = np.concatenate([np.zeros((len(notes), 1), dtype=np.float32),
                             np.cumsum(energies, axis=1)], axis=1)
    tot = np.concatenate([[0.0], np.cumsum(lm.sum(axis=1).astype(np.float32))])
    idx = np.arange(len(notes))

    passes = []
    # 第一遍：0~6s 起唱
    sc1, t0_1, tp1 = search(prefix, tot, idx, beats, ends_b, fps, n_frames,
                            np.arange(35.0, 135.0, 0.5), np.arange(0.0, 6.01, 0.05))
    print(f"[s04f] 第一遍：得分 {sc1:.4f}  起点 {t0_1:.2f}s  速度 {tp1:.1f} BPM  "
          f"结束 {t0_1 + total_beats * 60 / tp1:.1f}s")
    b1, frame_t = refine(prefix, beats, t0_1, tp1, fps, n_frames, len(notes))
    passes.append((t0_1, tp1, b1))

    # 第二遍：38~48s 起唱
    sc2, t0_2, tp2 = search(prefix, tot, idx, beats, ends_b, fps, n_frames,
                            np.arange(35.0, 135.0, 0.5), np.arange(38.0, 48.01, 0.05))
    print(f"[s04f] 第二遍：得分 {sc2:.4f}  起点 {t0_2:.2f}s  速度 {tp2:.1f} BPM  "
          f"结束 {t0_2 + total_beats * 60 / tp2:.1f}s")
    b2, _ = refine(prefix, beats, t0_2, tp2, fps, n_frames, len(notes))
    passes.append((t0_2, tp2, b2))

    n_notes = len(notes)
    for i, n in enumerate(notes):
        s1 = int(b1[i])
        e1 = int(b1[i + 1]) if i + 1 < n_notes else s1 + 1
        n["t_start"] = float(frame_t[min(s1, n_frames - 1)])
        n["t_end"] = float(frame_t[min(max(e1 - 1, s1), n_frames - 1)])
        seg = prefix[i, min(e1, n_frames)] - prefix[i, min(s1, n_frames)]
        n["fit"] = float(seg / max(e1 - s1, 1))

        s2 = int(b2[i])
        e2 = int(b2[i + 1]) if i + 1 < n_notes else s2 + 1
        n["p2_start"] = float(frame_t[min(s2, n_frames - 1)])
        n["p2_end"] = float(frame_t[min(max(e2 - 1, s2), n_frames - 1)])
        seg2 = prefix[i, min(e2, n_frames)] - prefix[i, min(s2, n_frames)]
        n["p2_fit"] = float(seg2 / max(e2 - s2, 1))

    fits = np.array([n["fit"] for n in notes])
    fits2 = np.array([n["p2_fit"] for n in notes])
    print(f"[s04f] 第一遍逐音拟合：均值 {fits.mean():.3f} 中位 {np.median(fits):.3f} "
          f"最低 {fits.min():.3f}")
    print(f"[s04f] 第二遍逐音拟合：均值 {fits2.mean():.3f} 中位 {np.median(fits2):.3f} "
          f"最低 {fits2.min():.3f}")

    mc.write_json(mc.WORK_DIR / "timeline.json", {
        "t0": t0_1, "tempo": tp1, "total_beats": total_beats,
        "passes": [{"t0": t0_1, "tempo": tp1, "score": sc1},
                   {"t0": t0_2, "tempo": tp2, "score": sc2}],
        "fit_mean": float(fits.mean()), "notes": notes,
    })
    print(f"[s04f] → {mc.WORK_DIR / 'timeline.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
