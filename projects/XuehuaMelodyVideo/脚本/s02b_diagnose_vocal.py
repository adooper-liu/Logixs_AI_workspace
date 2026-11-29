# -*- coding: utf-8 -*-
"""诊断：怎么才能从伴奏里把旋律（人声）基频提出来。

依次试：
  A. 原始
  B. 高通（压掉伴奏低音）
  C. 高通 + HPSS 谐波成分（压掉鼓点/瞬态）
  D. 高通 + HPSS + 放宽 CMND 阈值

输出每种的：有声帧占比、检出音高段数、音高量化误差（离最近半音多远）
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import s02_pitch_track as s02


def highpass(x: np.ndarray, fc: float) -> np.ndarray:
    tmp = mc.WORK_DIR / f"_hp_{int(fc)}.wav"
    mc.run_ffmpeg(["-i", str(mc.WORK_DIR / "voice_44k.wav"),
                   "-af", f"highpass=f={fc},highpass=f={fc}",
                   "-ac", "1", "-ar", str(mc.SAMPLE_RATE), "-sample_fmt", "s16", str(tmp)])
    return mc.read_wav_mono(tmp)


def hpss_harmonic(x: np.ndarray) -> np.ndarray:
    """Fitzgerald 2010 的中值滤波法：谐波成分 = 沿时间轴中值滤波。"""
    win, hop = 2048, 512
    F = 1 + max(0, (len(x) - win) // hop)
    idx = np.arange(F) * hop
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[idx]
    frames = (frames - frames.mean(axis=1, keepdims=True)).astype(np.float32)
    frames *= np.hanning(win).astype(np.float32)
    spec = np.abs(np.fft.rfft(frames, axis=1)).T          # (freq, F)
    harm = ndimage.median_filter(spec, size=(1, 17))
    return spec, harm


def track(x: np.ndarray, threshold: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    F = 1 + max(0, (len(x) - mc.FRAME_LEN) // mc.HOP_LEN)
    idx = np.arange(F) * mc.HOP_LEN
    frames = np.lib.stride_tricks.sliding_window_view(x, mc.FRAME_LEN)[idx]
    frames = (frames - frames.mean(axis=1, keepdims=True)).astype(np.float32)
    frames *= np.hanning(mc.FRAME_LEN).astype(np.float32)
    rms = np.sqrt((frames.astype(np.float64) ** 2).mean(axis=1))
    s02.CMND_THRESHOLD = threshold
    cmnd, _a, lag_min, _l = s02.compute_cmnd(frames)
    periods, ok = s02.pick_period(cmnd, lag_min)
    f0 = np.zeros(F)
    f0[ok] = (mc.SAMPLE_RATE / np.maximum(periods, 1))[ok]
    f0 = s02.refine_f0_spectral(frames, f0)
    thr = max(float(np.percentile(rms, 20)) * 1.15, 1e-4)
    voiced = ok & (rms > thr) & (f0 >= mc.F0_MIN) & (f0 <= mc.F0_MAX)
    times = (idx + mc.FRAME_LEN / 2) / mc.SAMPLE_RATE
    return times, f0, voiced, rms


def report(tag: str, x: np.ndarray, threshold: float = 0.30) -> None:
    times, f0, voiced, rms = track(x, threshold)
    vr = float(voiced.mean())
    vals = f0[voiced]
    if len(vals) == 0:
        print(f"{tag}: 无有效帧")
        return
    midi = mc.hz_to_midi(vals)
    err = np.abs(midi - np.round(midi))
    runs = s02.segment_runs(times, f0, voiced, rms)
    print(f"{tag:<34} 有声 {vr:>6.1%}  音高段 {len(runs):>4}  "
          f"量化误差中位 {np.median(err):.3f}半音  音高范围 "
          f"{np.round(mc.hz_to_midi(vals).min(),1)}~{np.round(mc.hz_to_midi(vals).max(),1)}")
    return runs


def main() -> int:
    raw = mc.read_wav_mono(mc.WORK_DIR / "voice_44k.wav")
    report("A 原始(阈值0.30)", raw)

    hp = highpass(raw, 170)
    report("B 高通170", hp)

    spec, harm = hpss_harmonic(hp)
    # 谐波成分反合成回时域
    mag = harm
    phase = np.angle(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(hp, mc.FRAME_LEN)[::mc.HOP_LEN], axis=1))
    frames = np.fft.irfft(mag * np.exp(1j * phase), n=mc.FRAME_LEN, axis=1) * np.hanning(mc.FRAME_LEN)
    hop = mc.HOP_LEN
    out = np.zeros(len(hp))
    wsum = np.zeros(len(hp))
    wnd = np.hanning(mc.FRAME_LEN)
    for i in range(frames.shape[0]):
        s = i * hop
        e = s + mc.FRAME_LEN
        out[s:e] += frames[i] * wnd
        wsum[s:e] += wnd
    harm_sig = out / np.maximum(wsum, 1e-6)
    report("C 高通170+HPSS谐波", harm_sig)
    report("D 高通170+HPSS谐波(阈值0.45)", harm_sig, 0.45)
    report("E 高通170(阈值0.45)", hp, 0.45)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
