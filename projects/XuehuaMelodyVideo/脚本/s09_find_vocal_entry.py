# -*- coding: utf-8 -*-
"""s09：定位人声真正进入的时刻。

思路
----
1) 能量包络：看清整段结构（哪里是乐句、哪里是静音）。
2) 颤音（vibrato）检测：人声持续音的基频有 4~8 Hz 的周期抖动，
   拨弦/键盘类乐器没有。这是"人声 vs 器乐"最可靠的判别特征。
   用模板约束的谐波求和跟踪基频（只在谱面出现过的音高里找），
   再看基频轨迹的 3.5~9 Hz 调制能量。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
from s04_template_align import build_notes  # noqa: E402

HOP = 256
WIN = 1024


def template_f0(x: np.ndarray, pitches: list[int]) -> tuple[np.ndarray, np.ndarray]:
    """模板约束的基频跟踪：每帧在候选音高里取谐波和最大者。"""
    sr = mc.SAMPLE_RATE
    n_frames = 1 + (len(x) - WIN) // HOP
    frames = np.lib.stride_tricks.sliding_window_view(x, WIN)[::HOP][:n_frames]
    window = np.hanning(WIN).astype(np.float32)
    spec = np.abs(np.fft.rfft(frames.astype(np.float64) * window, axis=1))
    freqs = np.fft.rfftfreq(WIN, 1.0 / sr)
    freqs = freqs[1:]
    spec = spec[:, 1:]
    med = np.median(spec) + 1e-12
    spec = np.log1p(spec / med)

    # 每个候选音高的谐波权重
    h = np.zeros((len(pitches), len(freqs)), dtype=np.float32)
    for i, p in enumerate(pitches):
        f0 = mc.midi_to_hz(p)
        for k, w in ((1, 1.0), (2, 0.7), (3, 0.5), (4, 0.35), (5, 0.25)):
            f = f0 * k
            if f > freqs[-1]:
                break
            j = int(np.argmin(np.abs(freqs - f)))
            h[i, max(0, j - 1):j + 2] += w
    sal = spec @ h.T                       # (frames, pitches)
    best = np.argmax(sal, axis=1)
    conf = sal.max(axis=1) / (sal.sum(axis=1) + 1e-9)
    f0 = np.array([mc.midi_to_hz(pitches[b]) for b in best])
    return f0, conf


def main() -> int:
    notes = build_notes()
    pitches = sorted({n["midi"] for n in notes})
    print(f"[s09] 谱面音高集合（{len(pitches)} 个）："
          f"{[mc.midi_to_hz(p) for p in pitches][:5]} ... ")

    x = mc.read_wav_mono(mc.WORK_DIR / "voice_44k.wav")
    sr = mc.SAMPLE_RATE
    dur = len(x) / sr

    # --- 1) 能量包络（0.5s 一格）---
    hop_s = 0.5
    n_bin = int(dur / hop_s)
    rms = np.array([
        float(np.sqrt(np.mean(x[i * int(hop_s * sr):(i + 1) * int(hop_s * sr)] ** 2)))
        for i in range(n_bin)])
    peak = rms.max() + 1e-12
    print("\n[s09] 能量包络（每格 0.5s，█ 越多越响）：")
    for i in range(0, n_bin, 10):
        chunk = rms[i:i + 10]
        bars = "".join("█" if v / peak > 0.45 else ("▓" if v / peak > 0.22 else
                                                  ("░" if v / peak > 0.08 else " "))
                       for v in chunk)
        print(f"  {i * hop_s:5.1f}s |{bars}|")

    # --- 2) 颤音检测 ---
    f0, conf = template_f0(x, pitches)
    t = np.arange(len(f0)) * HOP / sr
    cents = 1200 * np.log2(f0 / np.array([mc.midi_to_hz(p) for p in pitches])[0])  # 相对最低音
    # 以 100 cents 为单位（半音）
    semis = np.log2(f0 / mc.midi_to_hz(pitches[0]))

    # 3.5~9 Hz 调制能量（每 0.5s 窗口）
    win = int(0.6 * sr / HOP)
    vib = np.zeros(len(f0))
    for i in range(0, len(f0) - win, max(1, win // 4)):
        seg = semis[i:i + win]
        seg = seg - np.median(seg)
        if np.std(seg) < 1e-6:
            continue
        sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        fr = np.fft.rfftfreq(len(seg), HOP / sr)
        m = (fr >= 3.5) & (fr <= 9.0)
        if m.any():
            vib[i:i + win] = np.maximum(vib[i:i + win], sp[m].max())

    # 汇总到 1s 格
    print("\n[s09] 颤音强度（每格 1s，▁~█ 相对大小）：")
    per = int(1.0 * sr / HOP)
    levels = "▁▂▃▄▅▆▇█"
    vmax = np.percentile(vib[vib > 0], 95) + 1e-12
    for i in range(0, len(vib) - per, per):
        v = float(np.median(vib[i:i + per]))
        lv = int(min(len(levels) - 1, v / vmax * len(levels)))
        print(f"  {i * HOP / sr:5.1f}s {levels[lv]}  {v:.3f}", end="   |")
        if (i // per) % 6 == 5:
            print()
    print()

    # --- 3) 颤音显著区间的起止 ---
    thr = np.percentile(vib[vib > 0], 70)
    print(f"\n[s09] 颤音阈值 {thr:.3f}")
    # 逐 0.5s 打印颤音与能量，供人工看结构
    print("[s09] 0.5s 粒度：时刻 / 颤音 / 能量")
    for i in range(0, len(vib) - per // 2, per // 2):
        v = float(np.median(vib[i:i + per // 2]))
        r = float(rms[min(int((i * HOP / sr) / hop_s), n_bin - 1)])
        mark = " <<<" if v > thr and r / peak > 0.3 else ""
        print(f"   {i * HOP / sr:5.1f}s  颤音{v:6.3f}  能量{r / peak:5.2f}{mark}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
