# -*- coding: utf-8 -*-
"""对位：把简谱模板对齐到范唱音频，并从音频反推调号与八度。

为什么不用纯色度 DTW / 基频轮廓
--------------------------------
伴奏会弹同一段旋律，色度轮廓区分不开"伴奏在弹"和"人在唱"。
这里用「整份简谱当模板在频谱上搜 (起点, 速度)」：音高**序列**的独特性极强，
伴奏仿不出来。

判据：逐音峰值归一化
---------------------
r_i = 该音高在预期时刻的平均能量 ÷ 该音高在全曲任意等长窗口的最大平均能量。
正确对位时逐音 r_i ≈ 1；贴合率 = r_i > 0.6 的音符占比。
（早期版本用"命中能量÷区间总能量"，分母在稀疏的器乐前奏里过小，
会把前奏误判成演唱，贴合率只有 47.5%。）

流程
----
1. 解码音频 → 对数频谱
2. **调号检测**：按"主音候选 × 大调音阶"统计音频在该组音高上的总能量，取最大
3. 全局搜 (起点, 速度)，按贴合率取最优 → 得到演唱段
4. 逐行拟合「时间偏移 + 行内速度因子」（演唱有弹性，逐行不同）
5. 逐音精修边界（固定窗口，避免级联漂移）
6. **时值校正**：左→右贪心地用"音高能量在哪个时值点上掉下去"判定该音实际有多长
   （这一步能识别图片上看不出来的倚音）
7. 用校正后的时值重跑 3~5
8. **八度检测**：用精确八度的音高能量在 ±1 个八度里选能量最高的那个
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import config as C
from .utils import decode_audio_to_wav, read_wav_mono


# ---------------------------------------------------------------- 频谱
def log_spectrogram(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """对数频谱 + 原始幅度谱 + 频率轴。

    返回 (lm, freqs, spec)：
    * lm   —— log1p(幅度/中位数)，用于对位打分
    * spec —— 原始幅度，用于算音高显著度（调号判定）
    """
    F = 1 + max(0, (len(x) - C.STFT_WIN) // C.STFT_HOP)
    idx = np.arange(F) * C.STFT_HOP
    frames = np.lib.stride_tricks.sliding_window_view(x, C.STFT_WIN)[idx]
    frames = (frames - frames.mean(axis=1, keepdims=True)).astype(np.float32)
    frames *= np.hanning(C.STFT_WIN).astype(np.float32)
    spec = np.abs(np.fft.rfft(frames.astype(np.float64), axis=1))
    freqs = np.fft.rfftfreq(C.STFT_WIN, 1.0 / C.SAMPLE_RATE)
    band = (freqs >= C.FREQ_LO) & (freqs <= C.FREQ_HI)
    spec = spec[:, band]
    med = np.median(spec) + 1e-12
    lm = np.log1p(spec / med).astype(np.float32)
    return lm, freqs[band], spec


def _band_index(freqs: np.ndarray, f0: float) -> int:
    return int(np.argmin(np.abs(freqs - f0)))


def pitch_energy(lm: np.ndarray, freqs: np.ndarray, midi: int) -> np.ndarray:
    """某音高逐帧的谐波能量（基频 + 二次谐波），跨八度取最大。

    跨八度取最大是为了让对位对"八度点读错"不敏感 —— 八度由后面的音频反推兜底。
    """
    best = None
    for off in (-12, 0, 12):
        f0 = 440.0 * (2.0 ** ((midi + off - 69.0) / 12.0))
        if f0 < C.FREQ_LO or f0 > C.FREQ_HI:
            continue
        i1 = _band_index(freqs, f0)
        i2 = _band_index(freqs, 2 * f0)
        e = 0.55 * lm[:, i1] + 0.45 * lm[:, i2]
        best = e if best is None else np.maximum(best, e)
    if best is None:
        best = np.zeros(lm.shape[0], dtype=np.float32)
    return best.astype(np.float32)


def pitch_energy_exact(lm: np.ndarray, freqs: np.ndarray, midi: int) -> np.ndarray:
    """某音高逐帧能量，**限定精确八度**（基频 + 二次谐波，不跨八度）。"""
    f0 = 440.0 * (2.0 ** ((midi - 69.0) / 12.0))
    if f0 < C.FREQ_LO or f0 > C.FREQ_HI:
        return np.zeros(lm.shape[0], dtype=np.float32)
    i1 = _band_index(freqs, f0)
    i2 = _band_index(freqs, 2 * f0)
    return (0.55 * lm[:, i1] + 0.45 * lm[:, i2]).astype(np.float32)


# ---------------------------------------------------------------- 音符表
def degree_to_midi(degree: int, tonic: int, octave: int, acc: int) -> int:
    return tonic + C.SCALE_MAJOR[degree - 1] + 12 * octave + acc


def build_notes(score: dict, tonic: int) -> list[dict]:
    """把读谱结果摊平成一条音符序列。"""
    notes = []
    idx = 0
    for r in score["rows"]:
        for c in r["notes"]:
            notes.append({
                "idx": idx, "row": r["row"], "order": len(
                    [n for n in notes if n["row"] == r["row"]]),
                "comp": c["comp"], "degree": c["degree"], "acc": c.get("acc", 0),
                "grace": c.get("grace", False), "underline": c.get("underline", 0),
                "dotted": c.get("dotted", False),
                "beats": c["beats"], "dash_after": c.get("dash_after", 0.0),
                "x": c["x"], "y": c["y"], "w": c["w"], "h": c["h"],
                "cx": c["cx"], "cy": c["cy"],
                "octave": 0,
                "midi": degree_to_midi(c["degree"], tonic, 0, c.get("acc", 0)),
                "name": "",
            })
            idx += 1
    return notes


def cumulative_beats(notes: list[dict]) -> tuple[np.ndarray, np.ndarray, float]:
    """累计拍位。

    延长线（减时线）占用的拍数必须**顺延其后所有音**。
    只加在下一音上会让其后所有音的拍位前移，节奏模型错乱
    （表现为两个音被挤到同一时刻）。
    """
    cum = [0.0]
    for n in notes:
        cum.append(cum[-1] + n["beats"])
    for i, n in enumerate(notes):
        if n["dash_after"]:
            for j in range(i + 1, len(notes) + 1):
                cum[j] += n["dash_after"]
    arr = np.array(cum)
    return arr[:-1], arr[1:], arr[-1]


# ---------------------------------------------------------------- 调号
def detect_key_by_alignment(lm: np.ndarray, freqs: np.ndarray, score: dict,
                            dur: float, tempo_range, t0_range,
                            log=print) -> int:
    """用**对位贴合率**判定调号。

    为什么不用音高直方图：直方图会被伴奏低音和泛音带偏，实测 12 个候选的
    得分只差 10%，分不出主音。而"整份简谱当模板去搜"对音级极其敏感 ——
    错调时峰值能量落在错的频率上，贴合率会掉一大截。

    实测（雪花带来冬天的梦）：F 调 77.8% 明显领先，C# 调只有 64.7%。
    """
    best_pc, best_rate = 0, -1.0
    for pc in range(12):
        tonic = 60 + pc
        notes = build_notes(score, tonic)
        al = Aligner(lm, freqs, notes)
        beats, ends_b, _ = cumulative_beats(notes)
        rate, _t0, _tempo = al.search_global(beats, ends_b, dur,
                                              tempo_range[0], tempo_range[1],
                                              t0_range[0], t0_range[1],
                                              coarse=False)
        log(f"    调号候选 {midi_name(tonic):>4} 粗贴合率 {rate:.2%}")
        if rate > best_rate:
            best_pc, best_rate = pc, rate
    log(f"[对齐] 调号判定 = {midi_name(60 + best_pc)}（粗贴合率 {best_rate:.2%}）")
    return 60 + best_pc


def resolve_octaves(al: Aligner, notes: list[dict], tonic_ref: int,
                    t0: float, spb: float, row_shift: dict,
                    row_factor: dict) -> tuple[int, list[dict]]:
    """用演唱基频反推主音的八度，以及每个音的八度。

    做法：对每个音，取其演唱窗口内"该音级 ±1 个八度"里能量最高的那个。
    相对主音参考值取中位数，得到整首歌的八度偏移（主音实际在哪个八度）。
    """
    beats, ends_b, _ = cumulative_beats(notes)
    row_b0: dict[int, float] = {}
    for i, n in enumerate(notes):
        if n["row"] not in row_b0:
            row_b0[n["row"]] = float(beats[i])

    diffs = []
    chosen: list[tuple[int, float]] = []
    for i, n in enumerate(notes):
        row = n["row"]
        b0 = row_b0[row]
        f = row_factor.get(row, 1.0)
        d = row_shift.get(row, 0.0)
        st = t0 + (beats[i] - b0) * spb * f + b0 * spb + d
        en = t0 + (ends_b[i] - b0) * spb * f + b0 * spb + d
        s_f = int(np.clip(round(st * al.fps), 0, al.nf - 1))
        e_f = int(np.clip(round(en * al.fps), 1, al.nf))
        ref = tonic_ref + C.SCALE_MAJOR[n["degree"] - 1] + n["acc"]
        best_oc, best_v = 0, -1.0
        for oc in (-1, 0, 1):
            e = pitch_energy_exact(al.lm, al.freqs, ref + 12 * oc)
            v = float(e[s_f:e_f].mean()) if e_f > s_f else 0.0
            if v > best_v:
                best_oc, best_v = oc, v
        chosen.append((best_oc, best_v))
        diffs.append(12 * best_oc)

    # 整首歌的八度偏移：取能量加权的中位数
    wsum = sum(v for _, v in chosen) or 1.0
    offset = int(round(sum(12 * oc * v for oc, v in chosen) / wsum / 12.0)) * 12
    for i, n in enumerate(notes):
        oc, _v = chosen[i]
        n["octave"] = oc
        n["midi"] = tonic_ref + C.SCALE_MAJOR[n["degree"] - 1] + n["acc"] + 12 * oc
        n["name"] = midi_name(n["midi"])
    return tonic_ref + offset, notes


# ---------------------------------------------------------------- 对位器
class Aligner:
    """把模板对齐到音频。所有时间单位为秒。"""

    def __init__(self, lm: np.ndarray, freqs: np.ndarray, notes: list[dict]):
        self.lm = lm
        self.freqs = freqs
        self.notes = notes
        self.fps = C.SAMPLE_RATE / C.STFT_HOP
        self.nf = len(lm)
        self.E = np.stack([pitch_energy(lm, freqs, n["midi"]) for n in notes])
        self.cs = np.concatenate(
            [np.zeros((len(notes), 1), dtype=np.float32),
             np.cumsum(self.E, axis=1)], axis=1)
        self.peak = self._peaks()

    def _peaks(self) -> np.ndarray:
        """每个音高在全曲任意等长窗口的最大平均能量（峰值归一化的分母）。"""
        out = np.zeros(len(self.notes), dtype=np.float32)
        for i, n in enumerate(self.notes):
            L = max(1, int(round(n["beats"] * 60.0 / 96.0 * self.fps)))
            out[i] = float(((self.cs[i, L:] - self.cs[i, :-L]) / L).max())
        return out

    def r_profile(self, starts: np.ndarray, ends: np.ndarray,
                  sel: np.ndarray | None = None) -> np.ndarray:
        """逐音的峰值归一化能量。"""
        if sel is None:
            sel = np.ones(len(self.notes), dtype=bool)
        idx = np.nonzero(sel)[0]
        s = np.clip(np.round(starts * self.fps).astype(int), 0, self.nf - 1)
        e = np.clip(np.round(ends * self.fps).astype(int), 1, self.nf)
        L = np.maximum(e - s, 1)
        return ((self.cs[idx, e] - self.cs[idx, s]) / L) / self.peak[idx]

    # -------------------------------------------------- 时间模型
    def row_times(self, beats: np.ndarray, ends_b: np.ndarray,
                  t0: float, spb: float, row_shift: dict, row_factor: dict):
        """按拍位 + 逐行参数算出每个音的起止时刻。"""
        starts = np.zeros(len(self.notes))
        ends = np.zeros(len(self.notes))
        row_b0: dict[int, float] = {}
        for i, n in enumerate(self.notes):
            row = n["row"]
            if row not in row_b0:
                row_b0[row] = float(beats[i])
            b0 = row_b0[row]
            f = row_factor.get(row, 1.0)
            d = row_shift.get(row, 0.0)
            starts[i] = t0 + (beats[i] - b0) * spb * f + b0 * spb + d
            ends[i] = t0 + (ends_b[i] - b0) * spb * f + b0 * spb + d
        return starts, ends

    # -------------------------------------------------- 全局搜索
    def search_global(self, beats: np.ndarray, ends_b: np.ndarray,
                      dur: float, tempo_lo: float, tempo_hi: float,
                      t0_lo: float, t0_hi: float,
                      coarse: bool = True):
        """搜 (起点, 速度)，按贴合率取最优。粗搜后再细搜。"""
        t0_hi = min(t0_hi, max(0.0, dur - 1.0))

        def sweep(tempo_step, t0_step, lo_t, hi_t, lo_s, hi_s):
            best = (-1.0, 0.0, 0.0)
            for tempo in np.arange(lo_t, hi_t + 1e-9, tempo_step):
                spb = 60.0 / tempo
                for t0 in np.arange(lo_s, hi_s + 1e-9, t0_step):
                    st = t0 + beats * spb
                    en = t0 + ends_b * spb
                    if en[-1] >= dur or st[0] < 0:
                        continue
                    r = self.r_profile(st, en)
                    rate = float((r > C.FIT_THRESHOLD).mean())
                    if rate > best[0]:
                        best = (rate, float(t0), float(tempo))
            return best

        rate, t0, tempo = sweep(1.0, 0.10, tempo_lo, tempo_hi, t0_lo, t0_hi)
        if coarse:
            rate, t0, tempo = sweep(0.25, 0.02,
                                    max(tempo_lo, tempo - 1.5), min(tempo_hi, tempo + 1.5),
                                    max(t0_lo, t0 - 0.5), min(t0_hi, t0 + 0.5))
        return rate, t0, tempo

    # -------------------------------------------------- 逐行拟合
    def fit_rows(self, beats: np.ndarray, ends_b: np.ndarray,
                 t0: float, spb: float) -> tuple[dict, dict]:
        """逐行拟合「时间偏移 + 行内速度因子」。

        演唱有弹性（rubato）：每行的起唱点和行内速度都可能与全局网格有偏差。
        """
        row_shift: dict[int, float] = {}
        row_factor: dict[int, float] = {}
        base_st = t0 + beats * spb
        base_en = t0 + ends_b * spb
        for row in sorted({n["row"] for n in self.notes}):
            sel = np.array([n["row"] == row for n in self.notes])
            b0 = float(beats[sel][0])
            best = (-1.0, 0.0, 1.0)
            for fac in np.arange(C.ROW_FACTOR_RANGE[0],
                                 C.ROW_FACTOR_RANGE[1] + 1e-9, 0.005):
                for d in np.arange(-C.ROW_SHIFT_LIMIT, C.ROW_SHIFT_LIMIT + 1e-9, 0.02):
                    st = t0 + (beats[sel] - b0) * spb * fac + b0 * spb + d
                    en = t0 + (ends_b[sel] - b0) * spb * fac + b0 * spb + d
                    r = self.r_profile(st, en, sel)
                    rate = float((r > C.FIT_THRESHOLD).mean())
                    if rate > best[0]:
                        best = (rate, float(d), float(fac))
            row_shift[row] = best[1]
            row_factor[row] = best[2]
        return row_shift, row_factor

    # -------------------------------------------------- 逐音精修
    def refine_notes(self, base_st: np.ndarray, base_en: np.ndarray) -> np.ndarray:
        """逐音精修起唱边界。

        搜索窗口以"模型位置"为中心（固定），下界受前一个音约束、上界受后一个音约束。
        早前版本用"已精修的前一个音"做中心，导致误差级联（两个音被挤到同一时刻）。
        """
        span = C.REFINE_MS / 1000.0 * self.fps
        center = np.round(base_st * self.fps).astype(int)
        bnd = center.copy()
        n = len(self.notes)
        for _ in range(3):
            for i in range(n):
                lo = max(center[i] - int(span), bnd[i - 1] + 1 if i > 0 else 0)
                hi = min(center[i] + int(span),
                         bnd[i + 1] - 1 if i + 1 < n else self.nf - 1,
                         int(round(base_en[i] * self.fps)) - 1)
                if hi <= lo:
                    continue
                cands = np.arange(lo, hi + 1)
                seg = self.cs[i, cands + 1] - self.cs[i, cands]
                bnd[i] = int(cands[int(np.argmax(seg))])
            for i in range(1, n):
                if bnd[i] <= bnd[i - 1]:
                    bnd[i] = bnd[i - 1] + 1
        return bnd


# ---------------------------------------------------------------- 时值校正
def _slot_candidates(beats: float, dotted: bool) -> list[float]:
    """该音可能的时值（拍）。"""
    base = {0.0: [1.0], 0.25: [0.25], 0.5: [0.25, 0.5], 1.0: [0.25, 0.5, 1.0]}
    cands = base.get(round(beats, 2), [beats])
    if dotted:
        cands = [round(v * 1.5, 3) for v in cands]
    return sorted(set(cands))


def correct_durations(al: Aligner, notes: list[dict], t0: float, spb: float,
                      row_shift: dict, row_factor: dict,
                      log=None) -> tuple[list[dict], list[str]]:
    """用音频判定每个音实际有多长（图片上看不出来的倚音靠这一步找回来）。

    判据：该音的音高能量在"音符结束"之后会掉下去。
    对每个候选时值 d，比较
        inside  = 该音高在 [起, 起+d] 的平均能量
        outside = 该音高在 [起+d, 起+d+0.15s] 的平均能量
    inside - outside 最大的 d 就是这���音的真实长度。

    左→右贪心：每定一个音，后面的音的模型时刻就更新，后面的判定才准。
    """
    beats, ends_b, _ = cumulative_beats(notes)
    notes = [dict(n) for n in notes]
    changes: list[str] = []
    rows = sorted({n["row"] for n in notes})

    for row in rows:
        idxs = [i for i, n in enumerate(notes) if n["row"] == row]
        for i in idxs:
            n = notes[i]
            cands = _slot_candidates(n["beats"], n["dotted"])
            if len(cands) < 2:
                continue
            # 该音在当前拍位模型下的起唱时刻
            b0 = float(beats[[j for j, m in enumerate(notes)
                              if m["row"] == row][0]])
            f = row_factor.get(row, 1.0)
            d = row_shift.get(row, 0.0)
            start = t0 + (beats[i] - b0) * spb * f + b0 * spb + d
            e = al.E[i]
            s_f = int(np.clip(round(start * al.fps), 0, al.nf - 2))
            best, best_score = n["beats"], -1e9
            cur_score = None
            for cand in cands:
                dur_f = int(round(cand * spb * f * al.fps))
                if dur_f < 2:
                    continue
                e1 = s_f + dur_f
                if e1 >= al.nf:
                    continue
                e2 = min(e1 + int(0.15 * al.fps), al.nf)
                inside = float(e[s_f:e1].mean())
                outside = float(e[e1:e2].mean()) if e2 > e1 else 0.0
                score = inside - outside
                if abs(cand - n["beats"]) < 1e-9:
                    cur_score = score
                if score > best_score:
                    best_score, best = score, cand
            # 只在证据明显更强时才改：避免演唱换气、颤音造成误判
            if cur_score is not None and best_score < cur_score * (1 + C.DURATION_MARGIN):
                continue
            if abs(best - n["beats"]) > 1e-9:
                changes.append(
                    f"行{n['row']} #{n['idx']} 级{n['degree']} "
                    f"{n['beats']:g} → {best:g} 拍")
                n["beats"] = best
                # 拍位变了，后面所有音的模型时刻都要跟着走
                beats, ends_b, _ = cumulative_beats(notes)
    return notes, changes


# ---------------------------------------------------------------- 八度
def midi_name(midi: int) -> str:
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return f"{names[midi % 12]}{midi // 12 - 1}"


# ---------------------------------------------------------------- 入口
def align_score(score: dict, audio_path: Path | str,
                tonic: int | None = None,
                tempo_range: tuple[float, float] = C.ALIGN_TEMPO_RANGE,
                t0_range: tuple[float, float] = C.ALIGN_T0_SEARCH,
                fix_durations: bool = False,
                log=print) -> dict:
    """把简谱对齐到音频，产出逐音时间轴。

    fix_durations：是否用音频反推时值（默认关）。
    实测这个思路不可靠 —— 演唱的时值受咬字、换气影响，和谱面写的时值本来就不同，
    拿音频去改会误判（雪花那首实测总拍数从 60 被改成 51）。
    谱面写的时值才是对的，个别音对不上时走"校对表"人工改更稳。

    返回 dict：t0 / tempo / total_beats / row_shift / row_factor / notes …
    """
    wav = Path(audio_path)
    if wav.suffix.lower() != ".wav":
        # 解码到临时目录，别在素材旁边落文件
        import tempfile
        tmp = Path(tempfile.mkdtemp(prefix="melodyvideo_")) / "audio.wav"
        wav = decode_audio_to_wav(audio_path, tmp)
    x = read_wav_mono(wav)
    dur = len(x) / C.SAMPLE_RATE
    lm, freqs, spec = log_spectrogram(x)
    log(f"[对齐] 音频 {dur:.1f}s，频谱帧 {len(lm)}")

    tonic_ref = detect_key_by_alignment(lm, freqs, score, dur,
                                        tempo_range, t0_range, log)
    notes = build_notes(score, tonic_ref)
    for n in notes:
        n["midi"] = degree_to_midi(n["degree"], tonic_ref, 0, n["acc"])

    al = Aligner(lm, freqs, notes)
    beats, ends_b, total_beats = cumulative_beats(notes)
    log(f"[对齐] 音符 {len(notes)} 个，总拍数 {total_beats:.2f}")

    rate, t0, tempo = al.search_global(beats, ends_b, dur,
                                       tempo_range[0], tempo_range[1],
                                       t0_range[0], t0_range[1])
    spb = 60.0 / tempo
    log(f"[对齐] 全局：t0={t0:.2f}s  tempo={tempo:.2f} BPM  贴合率 {rate:.2%}")

    row_shift, row_factor = al.fit_rows(beats, ends_b, t0, spb)
    for row in sorted(row_shift):
        log(f"[对齐] 行{row}：偏移 {row_shift[row]:+.2f}s  "
            f"速度×{row_factor[row]:.3f}")

    changes: list[str] = []
    if fix_durations:
        notes, changes = correct_durations(al, notes, t0, spb,
                                           row_shift, row_factor, log)
        for c in changes:
            log(f"[对齐] 时值校正 {c}")
        if changes:
            beats, ends_b, total_beats = cumulative_beats(notes)
            rate, t0, tempo = al.search_global(beats, ends_b, dur,
                                               tempo_range[0], tempo_range[1],
                                               t0_range[0], t0_range[1])
            spb = 60.0 / tempo
            row_shift, row_factor = al.fit_rows(beats, ends_b, t0, spb)
            log(f"[对齐] 校正后：t0={t0:.2f}s  tempo={tempo:.2f} BPM  "
                f"贴合率 {rate:.2%}  总拍数 {total_beats:.2f}")

    # 逐音精修边界
    base_st, base_en = al.row_times(beats, ends_b, t0, spb, row_shift, row_factor)
    bnd = al.refine_notes(base_st, base_en)
    frame_t = (np.arange(al.nf) * C.STFT_HOP + C.STFT_WIN / 2) / C.SAMPLE_RATE
    for i, n in enumerate(notes):
        s_f = int(bnd[i])
        e_f = int(round(base_en[i] * al.fps))
        n["t_start"] = float(frame_t[min(s_f, al.nf - 1)])
        n["t_end"] = float(frame_t[min(max(e_f - 1, s_f), al.nf - 1)])
        seg = al.cs[i, min(e_f, al.nf)] - al.cs[i, min(s_f, al.nf)]
        n["fit"] = float(seg / max(e_f - s_f, 1))

    tonic, notes = resolve_octaves(al, notes, tonic_ref, t0, spb,
                                    row_shift, row_factor)
    log(f"[对齐] 主音八度判定 = MIDI {tonic}（{midi_name(tonic)}）")

    r = al.r_profile(np.array([n["t_start"] for n in notes]),
                     np.array([n["t_end"] for n in notes]))
    for i, n in enumerate(notes):
        n["r"] = float(r[i])
    fits = np.array([n["fit"] for n in notes])
    fit_rate = float((r > C.FIT_THRESHOLD).mean())
    log(f"[对齐] 精修后贴合率 {fit_rate:.2%}  逐音拟合均值 {fits.mean():.3f}")
    for row in sorted({n["row"] for n in notes}):
        rp = np.array([r[i] for i, n in enumerate(notes) if n["row"] == row])
        log(f"        行{row}: 贴合率 {float((rp > C.FIT_THRESHOLD).mean()):.0%}  "
            f"均值 {rp.mean():.3f}")

    return {
        "tonic": tonic, "t0": t0, "tempo": tempo, "spb": spb,
        "total_beats": total_beats,
        "row_shift": {str(k): v for k, v in row_shift.items()},
        "row_factor": {str(k): v for k, v in row_factor.items()},
        "fit_rate": fit_rate, "fit_mean": float(fits.mean()),
        "duration_changes": changes,
        "notes": notes,
    }
