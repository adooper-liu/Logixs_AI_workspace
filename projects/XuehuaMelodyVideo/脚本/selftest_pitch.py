# -*- coding: utf-8 -*-
"""自测：用合成信号验证基频跟踪与音高分段是否正确。

不依赖客户素材，任何时候都可跑，用来证明算法本身没写错。

用法：
    python selftest_pitch.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import s02_pitch_track as s02  # noqa: E402


def synth(midi_seq: list[tuple[float, float]], sr: int = mc.SAMPLE_RATE) -> np.ndarray:
    """midi_seq: [(midi, dur_sec), ...]，生成带谐波+颤音+包络的单音序列。"""
    out = []
    for midi, dur in midi_seq:
        n = int(dur * sr)
        t = np.arange(n) / sr
        f0 = mc.midi_to_hz(midi) * (1.0 + 0.01 * np.sin(2 * np.pi * 5.0 * t))  # ±1% 颤音
        phase = 2 * np.pi * np.cumsum(f0) / sr
        sig = np.zeros(n)
        for h, amp in ((1, 1.0), (2, 0.5), (3, 0.3), (4, 0.15)):
            sig += amp * np.sin(h * phase)
        env = np.clip(t / 0.02, 0, 1) * np.clip((dur - t) / 0.02, 0, 1)
        out.append(sig * env)
    x = np.concatenate(out)
    return (x / max(np.max(np.abs(x)), 1e-9) * 0.7).astype(np.float32)


def analyze(x: np.ndarray):
    F = 1 + max(0, (len(x) - mc.FRAME_LEN) // mc.HOP_LEN)
    idx = np.arange(F) * mc.HOP_LEN
    frames = np.lib.stride_tricks.sliding_window_view(x, mc.FRAME_LEN)[idx]
    frames = (frames - frames.mean(axis=1, keepdims=True)).astype(np.float32)
    frames *= np.hanning(mc.FRAME_LEN).astype(np.float32)
    rms = np.sqrt((frames.astype(np.float64) ** 2).mean(axis=1))
    cmnd, _acf, lag_min, lag_max = s02.compute_cmnd(frames)
    periods, ok = s02.pick_period(cmnd, lag_min)
    f0 = np.zeros(F)
    f0[ok] = mc.SAMPLE_RATE / periods[ok]
    f0 = s02.refine_f0_spectral(frames, f0)
    return times_of(idx), f0, ok, rms


def times_of(idx: np.ndarray) -> np.ndarray:
    return (idx + mc.FRAME_LEN / 2) / mc.SAMPLE_RATE


def main() -> int:
    seq = [(72, 0.4), (74, 0.4), (76, 0.4), (72, 0.4),
           (69, 0.4), (67, 0.4), (64, 0.4), (60, 0.6)]
    x = synth(seq)
    times, f0, ok, rms = analyze(x)

    errs = []
    t = 0.0
    for midi, dur in seq:
        m = (times >= t + 0.1) & (times <= t + dur - 0.1)
        if m.sum() == 0:
            errs.append(("缺帧", midi, 0.0))
            t += dur
            continue
        med = float(np.median(f0[m]))
        cents = abs(1200 * np.log2(med / mc.midi_to_hz(midi))) if med > 0 else 9999
        errs.append(("ok", midi, cents))
        t += dur

    print("[自测] 音高误差（音分，1 半音=100 音分）：")
    worst = 0.0
    for tag, midi, c in errs:
        mark = "✓" if c < 30 else "✗"
        print(f"  {mark} 目标 MIDI {midi:>3}  偏差 {c:>8.1f} 音分")
        worst = max(worst, c)

    voiced_ratio = float(ok.mean())
    print(f"[自测] 检出周期帧占比 {voiced_ratio:.1%}（合成信号应接近 100%）")

    ok_all = worst < 30 and voiced_ratio > 0.85
    print(f"[自测] 结果：{'通过' if ok_all else '失败'}（最大偏差 {worst:.1f} 音分）")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
