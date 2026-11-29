# -*- coding: utf-8 -*-
"""实验：不同高通截止频率对基频提取的影响。

用途：为范唱音频挑一个能压掉伴奏低音、又不动旋律的高通截止频率。
用法：python exp_highpass.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import s02_pitch_track as s02  # noqa: E402

CUTOFFS = [0, 120, 150, 170, 190, 210, 240]

# 自然大调音阶（C 大调）内的半音集合，用于判断是否落在调内
MAJOR_SCALE = {0, 2, 4, 5, 7, 9, 11}


def track(x: np.ndarray):
    F = 1 + max(0, (len(x) - mc.FRAME_LEN) // mc.HOP_LEN)
    idx = np.arange(F) * mc.HOP_LEN
    frames = np.lib.stride_tricks.sliding_window_view(x, mc.FRAME_LEN)[idx]
    frames = (frames - frames.mean(axis=1, keepdims=True)).astype(np.float32)
    frames *= np.hanning(mc.FRAME_LEN).astype(np.float32)
    rms = np.sqrt((frames.astype(np.float64) ** 2).mean(axis=1))
    cmnd, _acf, lag_min, _lm = s02.compute_cmnd(frames)
    periods, ok = s02.pick_period(cmnd, lag_min)
    f0 = np.zeros(F)
    ok = ok & (periods > 0)
    f0[ok] = (mc.SAMPLE_RATE / np.maximum(periods, 1))[ok]
    thr = max(float(np.percentile(rms, 20)) * 1.2, 1e-4)
    voiced = ok & (rms > thr) & (f0 >= mc.F0_MIN) & (f0 <= mc.F0_MAX)
    f0 = s02.refine_f0_spectral(frames, f0)
    vidx = np.where(voiced)[0]
    if len(vidx):
        seg = mc.median_filter_1d(f0[vidx], 5)
        f0[vidx] = seg
    times = (idx + mc.FRAME_LEN / 2) / mc.SAMPLE_RATE
    runs = s02.segment_runs(times, f0, voiced, rms)
    return voiced, f0, runs


def main() -> int:
    src = mc.WORK_DIR / "voice_44k.wav"
    raw = mc.read_wav_mono(src)

    print(f"{'高通':>6} {'有声占比':>8} {'音高段':>6} {'中位半音误差':>12} {'调内占比':>9}")
    for cut in CUTOFFS:
        if cut == 0:
            x = raw
        else:
            tmp = mc.WORK_DIR / f"_hp{cut}.wav"
            mc.run_ffmpeg([
                "-i", str(src), "-af", f"highpass=f={cut},highpass=f={cut}",
                "-ac", "1", "-ar", str(mc.SAMPLE_RATE), "-sample_fmt", "s16", str(tmp),
            ])
            x = mc.read_wav_mono(tmp)

        voiced, f0, runs = track(x)
        vr = float(voiced.mean())
        vals = f0[voiced]
        if len(vals) == 0:
            print(f"{cut:>6} {vr:>7.1%} {len(runs):>6} {'-':>12} {'-':>9}")
            continue
        midi = mc.hz_to_midi(vals)
        err = np.abs(midi - np.round(midi))
        pc = np.mod(np.round(midi).astype(int), 12)
        in_scale = float(np.isin(pc, list(MAJOR_SCALE)).mean())
        print(f"{cut:>6} {vr:>7.1%} {len(runs):>6} {np.median(err):>12.3f} {in_scale:>8.1%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
