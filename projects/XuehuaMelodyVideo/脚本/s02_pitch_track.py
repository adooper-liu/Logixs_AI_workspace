"""s02：基频（f0）跟踪 + 音高切片。

用 CMND（累积均值归一化差分函数）逐帧求基频，比纯自相关更抗倍频/半频错误；
再把连续同音高的帧聚成"音高段（pitch run）"，供 s03 与谱面做序列对齐。

用法：
    python s02_pitch_track.py
产物：
    产出/work/pitch.npz         times / f0 / voiced / rms
    产出/work/pitch_runs.json   音高段列表（t0 / t1 / midi / hz）
    产出/work/f0_plot.png       基频曲线诊断图
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc

CMND_THRESHOLD = 0.15
VOICE_ACF_RATIO = 0.0     # 声噪判定改用能量 + CMND 谷深
MIN_RUN_SEC = 0.05
MERGE_GAP_SEC = 0.03


def compute_cmnd(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """返回 (cmnd, acf_norm) 两张表，索引 0 对应 lag=1。

    x: (F, N) 帧矩阵。
    """
    _F, N = x.shape
    n = 2 * N
    spec = np.fft.rfft(x, n=n, axis=1)
    acf = np.fft.irfft(spec * np.conj(spec), n=n, axis=1)[:, :N].astype(np.float64)

    energy = (x.astype(np.float64) ** 2).sum(axis=1)

    lag_max = int(mc.SAMPLE_RATE / mc.F0_MIN)
    lag_max = min(lag_max, N - 1)
    lag_min = int(mc.SAMPLE_RATE / mc.F0_MAX)
    lag_min = max(lag_min, 1)

    # 差分函数（YIN 形式）：
    #   d(tau) = sum_{j=tau}^{N-1} (x[j] - x[j-tau])^2
    #          = [E - cum(tau-1)] + cum(N-1-tau) - 2*r(tau)
    # 其中 E = sum(x^2)，cum(k) = sum_{i<=k} x[i]^2，r(tau) 为线性自相关。
    # 两项能量和都取自同一条前缀和；索引方向必须分清：
    #   cum(tau-1) 是"前 tau 个样本"，cum(N-1-tau) 是"前 N-tau 个样本"。
    x2 = x.astype(np.float32) ** 2
    cum = np.cumsum(x2, axis=1).astype(np.float64)     # (F, N)
    tau = np.arange(1, lag_max + 1)
    term_a = energy[:, None] - cum[:, :lag_max]                       # E - cum(tau-1)
    term_b = cum[:, N - 1 - tau]                                      # cum(N-1-tau)
    d = np.maximum(term_a + term_b - 2.0 * acf[:, 1: lag_max + 1], 0.0)
    tau_f = tau.astype(np.float64)
    cum_d = np.cumsum(d, axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        cmnd = d * tau_f / cum_d
    cmnd = np.nan_to_num(cmnd, nan=1.0, posinf=1.0)

    acf_norm = acf[:, 1: lag_max + 1] / (energy[:, None] + 1e-12)
    return cmnd, acf_norm, lag_min, lag_max


def pick_period(cmnd: np.ndarray, lag_min: int) -> tuple[np.ndarray, np.ndarray]:
    """在 CMND 上取第一个低于阈值的局部极小作为基频周期。"""
    F, L = cmnd.shape
    below = cmnd < CMND_THRESHOLD
    has = below.any(axis=1)
    first = np.argmax(below, axis=1)          # 第一个 True 的位置（无 True 时为 0）

    periods = np.zeros(F, dtype=np.float64)
    for f in range(F):
        if not has[f]:
            continue
        i = int(first[f])
        lo = max(0, i - 2)
        hi = min(L, i + 3)
        j = lo + int(np.argmin(cmnd[f, lo:hi]))
        tau = j + 1
        if tau < lag_min:
            tau = lag_min
        periods[f] = tau

    # 抛物线插值细化
    refined = periods.astype(np.float64).copy()
    valid = periods > 0
    idx = np.where(valid)[0]
    for f in idx:
        j = int(periods[f]) - 1
        if 0 < j < L - 1:
            y0, y1, y2 = cmnd[f, j - 1], cmnd[f, j], cmnd[f, j + 1]
            denom = (y0 - 2 * y1 + y2)
            if abs(denom) > 1e-9:
                delta = 0.5 * (y0 - y2) / denom
                if abs(delta) <= 1.0:
                    refined[f] = (j + 1) + delta
    return refined, valid


def refine_f0_spectral(frames: np.ndarray, rough: np.ndarray) -> np.ndarray:
    """用功率谱峰值精修基频。

    CMND 给出粗周期后，在其附近 ±18% 内找频谱峰并做抛物线插值，
    偏差可降到几音分（纯 CMND 有 ~50 音分的系统性偏差）。
    谱峰不显著时（可能是伴奏盖住基频）退回 CMND 粗值。
    """
    F, N = frames.shape
    mag = np.abs(np.fft.rfft(frames.astype(np.float64), axis=1))
    freqs = np.fft.rfftfreq(N, 1.0 / mc.SAMPLE_RATE)
    out = rough.copy()

    for i in range(F):
        v = rough[i]
        if not np.isfinite(v) or v <= 0:
            continue
        band = (freqs >= v * 0.85) & (freqs <= v * 1.18)
        if not band.any():
            continue
        bins = np.where(band)[0]
        seg = mag[i, bins]
        peak = bins[int(np.argmax(seg))]
        salience = float(seg.max() / (np.median(seg) + 1e-12))
        if salience < 3.0:
            continue
        if 0 < peak < len(mag[i]) - 1:
            a, b, c = np.log(mag[i, peak - 1] + 1e-12), np.log(mag[i, peak] + 1e-12), np.log(mag[i, peak + 1] + 1e-12)
            den = a - 2 * b + c
            delta = 0.5 * (a - c) / den if abs(den) > 1e-9 else 0.0
            if abs(delta) <= 1.0:
                out[i] = (peak + delta) * mc.SAMPLE_RATE / N
            else:
                out[i] = peak * mc.SAMPLE_RATE / N
        else:
            out[i] = peak * mc.SAMPLE_RATE / N
    return out


def segment_runs(times, f0, voiced, rms) -> list[dict]:
    """把连续同音高的帧聚成音高段。"""
    n = len(times)
    runs: list[dict] = []
    i = 0
    while i < n:
        if not voiced[i] or not np.isfinite(f0[i]):
            i += 1
            continue
        j = i + 1
        while j < n and voiced[j] and np.isfinite(f0[j]):
            if abs(mc.hz_to_midi(f0[j]) - mc.hz_to_midi(f0[j - 1])) > 0.9:
                break
            j += 1
        dur = times[j - 1] - times[i]
        if dur >= MIN_RUN_SEC:
            seg = f0[i:j]
            med = float(np.median(seg))
            runs.append({
                "t0": float(times[i]),
                "t1": float(times[j - 1]),
                "hz": round(med, 3),
                "midi": round(float(mc.hz_to_midi(med)), 3),
            })
        i = max(j - 1, i + 1)

    # 合并间隔很短的相邻段
    merged: list[dict] = []
    for r in runs:
        if merged and (r["t0"] - merged[-1]["t1"]) < MERGE_GAP_SEC and \
           abs(r["midi"] - merged[-1]["midi"]) < 0.9:
            merged[-1]["t1"] = r["t1"]
            merged[-1]["hz"] = round(float(np.median([merged[-1]["hz"], r["hz"]])), 3)
            merged[-1]["midi"] = round(float(mc.hz_to_midi(merged[-1]["hz"])), 3)
        else:
            merged.append(r)
    return merged


def plot_f0(times, f0, voiced, path: Path) -> None:
    W, H = 1400, 420
    img = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(img)
    m_l, m_r, m_t, m_b = 60, 20, 20, 40

    def x_of(t):
        t0, t1 = float(times[0]), float(times[-1])
        return m_l + (W - m_l - m_r) * (t - t0) / max(t1 - t0, 1e-9)

    def y_of(hz):
        lo, hi = np.log2(mc.F0_MIN), np.log2(mc.F0_MAX)
        v = np.log2(max(hz, 1e-6))
        return m_t + (H - m_t - m_b) * (hi - v) / (hi - lo)

    # 半音网格（以 A4=440 为基准）
    for midi in range(48, 85, 12):
        hz = mc.midi_to_hz(midi)
        y = y_of(hz)
        dr.line([(m_l, y), (W - m_r, y)], fill=(220, 220, 220))
        dr.text((6, y - 6), f"C{midi-12}", fill=(120, 120, 120))

    pts = []
    for t, f, v in zip(times, f0, voiced, strict=False):
        if v and np.isfinite(f) and f > 0:
            pts.append((x_of(t), y_of(f)))
    if len(pts) > 1:
        dr.line(pts, fill=(30, 90, 200), width=2)
    dr.text((m_l, H - 24), "0s", fill=(80, 80, 80))
    dr.text((W - m_r - 60, H - 24), f"{float(times[-1]):.1f}s", fill=(80, 80, 80))
    img.save(path)


def main() -> int:
    mc.ensure_dirs()
    wav = mc.WORK_DIR / "voice_44k.wav"
    if not wav.is_file():
        print("[s02] 缺少 voice_44k.wav，请先跑 s01_prepare_audio.py")
        return 1

    x = mc.read_wav_mono(wav)
    F = 1 + max(0, (len(x) - mc.FRAME_LEN) // mc.HOP_LEN)
    idx = np.arange(F) * mc.HOP_LEN
    frames = np.lib.stride_tricks.sliding_window_view(x, mc.FRAME_LEN)[idx]
    frames = (frames - frames.mean(axis=1, keepdims=True)).astype(np.float32)
    frames *= np.hanning(mc.FRAME_LEN).astype(np.float32)

    rms = np.sqrt((frames.astype(np.float64) ** 2).mean(axis=1))
    cmnd, _acf_norm, lag_min, _lag_max = compute_cmnd(frames)
    periods, voiced_raw = pick_period(cmnd, lag_min)

    f0 = np.zeros(F, dtype=np.float64)
    ok = voiced_raw & (periods > 0)
    f0[ok] = mc.SAMPLE_RATE / periods[ok]

    energy_thr = max(float(np.percentile(rms, 20)) * 1.2, 1e-4)
    voiced = ok & (rms > energy_thr) & (f0 >= mc.F0_MIN) & (f0 <= mc.F0_MAX)

    # 中值滤波压掉倍频跳变（仅在连续有声帧内做，不跨静音）
    f0_f = f0.copy()
    voiced_idx = np.where(voiced)[0]
    if len(voiced_idx):
        seg = f0[voiced_idx]
        seg = mc.median_filter_1d(seg, 5)
        f0_f[voiced_idx] = seg

    # 频谱精修（消除 CMND 的系统偏差）
    f0_f = refine_f0_spectral(frames, f0_f)

    times = (idx + mc.FRAME_LEN / 2) / mc.SAMPLE_RATE
    np.savez_compressed(
        mc.WORK_DIR / "pitch.npz",
        times=times, f0=f0_f, voiced=voiced, rms=rms,
    )

    runs = segment_runs(times, f0_f, voiced, rms)
    mc.write_json(mc.WORK_DIR / "pitch_runs.json", runs)
    plot_f0(times, f0_f, voiced, mc.WORK_DIR / "f0_plot.png")

    voiced_ratio = float(voiced.mean()) if F else 0.0
    print(f"[s02] 帧数 {F}  有声帧占比 {voiced_ratio:.1%}")
    print(f"[s02] 检出音高段 {len(runs)} 个")
    if runs:
        print(f"[s02] 首段 {runs[0]['t0']:.2f}s(midi {runs[0]['midi']})  "
              f"末段 {runs[-1]['t1']:.2f}s(midi {runs[-1]['midi']})")
    print(f"[s02] → {mc.WORK_DIR / 'f0_plot.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
