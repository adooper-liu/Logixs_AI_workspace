# -*- coding: utf-8 -*-
"""s04：谱面模板 ↔ 范唱 对位（全局时间伸缩搜索 + 逐音边界精修）。

模板 = 99 个音符的「音高 + 时值」。音高序列的独特性极强，伴奏仿不出来，
所以在频谱上搜 (起始时刻 t0, 速度 tempo) 能锁定唯一解。

产出：
    产出/work/timeline.json
    产出/work/校准表.csv
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import score_notes as sn  # noqa: E402

STFT_WIN = 2048
STFT_HOP = 512
FREQ_LO, FREQ_HI = 90.0, 2000.0
REFINE_MS = 90


def build_notes() -> list[dict]:
    comps = mc.read_json(mc.WORK_DIR / "score_components.json")
    rhythm = mc.read_json(mc.WORK_DIR / "score_rhythm.json")
    by_row = {r["row"]: r["notes"] for r in comps}
    notes = []
    for row in sorted(sn.ROW_NOTES):
        row_comps = by_row[row]
        rmap = {it["comp"]: it for it in rhythm[str(row)]["items"]}
        dash_after: dict[int, float] = {}
        for d in rhythm[str(row)]["dashes"]:
            dash_after[d["after_comp"]] = d["beats"]
        for order, (ci, deg, octv, acc) in enumerate(sn.ROW_NOTES[row]):
            c = row_comps[ci]
            it = rmap[ci]
            # 八度以人工读谱表为准。
            # 自动墨点检测曾把下划线端点/附点误判成八度点（99 音里错 22 个，
            # 冒出 A5/G5/D6 等不可能音高），已用旋律线轮廓的音高相关性交叉验证：
            # 换成人工八度后，7 条曲线与音高的相关系数从 -0.18~-0.38 升到 -0.88~-0.97
            # （见 脚本/s05j_manual_contour.py）。
            octave = octv
            midi = sn.note_midi(deg, octave, acc)
            notes.append({
                "idx": len(notes), "row": row, "order": order, "comp": ci,
                "degree": deg, "octave": octave, "acc": acc,
                "midi": midi, "name": sn.note_name(midi),
                "beats": it["beats"], "dash_after": dash_after.get(ci, 0.0),
                "x": c["x"], "y": c["y"], "w": c["w"], "h": c["h"],
                "cx": c["cx"], "cy": c["cy"],
            })
    return notes


def log_spectrogram(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    F = 1 + max(0, (len(x) - STFT_WIN) // STFT_HOP)
    idx = np.arange(F) * STFT_HOP
    frames = np.lib.stride_tricks.sliding_window_view(x, STFT_WIN)[idx]
    frames = (frames - frames.mean(axis=1, keepdims=True)).astype(np.float32)
    frames *= np.hanning(STFT_WIN).astype(np.float32)
    spec = np.abs(np.fft.rfft(frames.astype(np.float64), axis=1))
    freqs = np.fft.rfftfreq(STFT_WIN, 1.0 / mc.SAMPLE_RATE)
    band = (freqs >= FREQ_LO) & (freqs <= FREQ_HI)
    spec = spec[:, band]
    med = np.median(spec) + 1e-12
    lm = np.log1p(spec / med).astype(np.float32)
    return lm, freqs[band]


def pitch_energy(lm: np.ndarray, freqs: np.ndarray, midi: int) -> np.ndarray:
    """某音高在每一帧的谐波能量（基频 + 二次谐波），跨八度取最大。"""
    best = None
    for off in (-12, 0, 12):
        f0 = mc.midi_to_hz(midi + off)
        if f0 < FREQ_LO or f0 > FREQ_HI:
            continue
        i1 = int(np.argmin(np.abs(freqs - f0)))
        i2 = int(np.argmin(np.abs(freqs - 2 * f0)))
        e = 0.55 * lm[:, i1] + 0.45 * lm[:, i2]
        best = e if best is None else np.maximum(best, e)
    if best is None:
        best = np.zeros(lm.shape[0], dtype=np.float32)
    return best.astype(np.float32)


def main() -> int:
    mc.ensure_dirs()
    notes = build_notes()
    # 累计拍数（含延长线）
    cum = [0.0]
    for n in notes:
        cum.append(cum[-1] + n["beats"])
    # 延长线（减时线）占用的拍数要顺延其后所有音的起点。
    # 只加在下一音上会让其后所有音的拍位前移，节奏模型错乱。
    for i, n in enumerate(notes):
        if n["dash_after"]:
            for j in range(i + 1, len(notes) + 1):
                cum[j] += n["dash_after"]
    total_beats = cum[-1]
    print(f"[s04] 音符 {len(notes)} 个，总拍数 {total_beats:.2f}")

    wav = mc.WORK_DIR / "voice_44k.wav"
    x = mc.read_wav_mono(wav)
    lm, freqs = log_spectrogram(x)
    fps = mc.SAMPLE_RATE / STFT_HOP
    dur = len(x) / mc.SAMPLE_RATE
    print(f"[s04] 频谱帧 {len(lm)}（{STFT_HOP / mc.SAMPLE_RATE * 1000:.1f} ms/帧），音频 {dur:.1f}s")

    energies = np.stack([pitch_energy(lm, freqs, n["midi"]) for n in notes])
    prefix = np.concatenate([np.zeros((len(notes), 1), dtype=np.float32),
                             np.cumsum(energies, axis=1)], axis=1)
    # 每帧总能量（作为分母，使指标与速度/长度无关）
    total_energy = np.cumsum(lm.sum(axis=1).astype(np.float32))
    total_energy = np.concatenate([[0.0], total_energy])

    # ---- 全局搜索 (t0, tempo) ----
    tempos = np.arange(35.0, 135.0, 0.5)
    t0s = np.arange(0.0, 6.01, 0.05)
    best = None
    beats = np.array(cum[:-1])
    n_notes = len(notes)
    idx_notes = np.arange(n_notes)
    for tempo in tempos:
        spb = 60.0 / tempo
        for t0 in t0s:
            starts = (t0 + beats * spb) * fps
            ends = (t0 + np.array(cum[1:]) * spb) * fps
            if ends[-1] < 5 or starts[0] < 0 or ends[-1] >= len(lm):
                continue
            s = np.clip(np.round(starts).astype(int), 0, len(lm) - 1)
            e = np.clip(np.round(ends).astype(int), 1, len(lm))
            num = float(np.sum(prefix[idx_notes, e] - prefix[idx_notes, s]))
            den = float(total_energy[e[-1]] - total_energy[s[0]])
            if den <= 1e-6:
                continue
            score = num / den
            if best is None or score > best[0]:
                best = (score, float(t0), float(tempo))
    score, best_t0, best_tempo = best
    t0, tempo = best_t0, best_tempo
    spb = 60.0 / tempo
    print(f"[s04] 最佳：t0={t0:.2f}s  tempo={tempo:.1f} BPM  平均得分 {score:.4f}")
    print(f"[s04] 推算全长 {t0 + total_beats * spb:.1f}s")

    # 得分分布（判断匹配是否唯一可靠）
    all_scores = []
    for tp in tempos[::2]:
        spb2 = 60.0 / tp
        for off in t0s[::2]:
            starts = (off + beats * spb2) * fps
            ends = (off + np.array(cum[1:]) * spb2) * fps
            if ends[-1] < 5 or starts[0] < 0 or ends[-1] >= len(lm):
                continue
            s = np.clip(np.round(starts).astype(int), 0, len(lm) - 1)
            e = np.clip(np.round(ends).astype(int), 1, len(lm))
            num = float(np.sum(prefix[idx_notes, e] - prefix[idx_notes, s]))
            den = float(total_energy[e[-1]] - total_energy[s[0]])
            if den <= 1e-6:
                continue
            all_scores.append(num / den)
    all_scores = np.array(all_scores)
    print(f"[s04] 得分分布：中位 {np.median(all_scores):.4f}，"
          f"最佳/中位 = {score / max(np.median(all_scores), 1e-9):.2f}×")

    # ---- 逐音边界精修 ----
    starts = (t0 + beats * spb) * fps
    ends = (t0 + np.array(cum[1:]) * spb) * fps
    span = REFINE_MS / 1000.0 * fps
    bnd = np.round(starts).astype(int)
    for it in range(3):
        for i in range(n_notes):
            lo = max(bnd[i - 1] + 1 if i > 0 else 0, int(bnd[i] - span))
            hi = min(int(bnd[i] + span), int(bnd[i + 1]) - 1 if i + 1 < n_notes else len(lm) - 1)
            if hi <= lo:
                continue
            cands = np.arange(lo, hi + 1)
            seg = prefix[i, cands + 1] - prefix[i, cands]
            bnd[i] = int(cands[int(np.argmax(seg))])
        # 保持单调
        for i in range(1, n_notes):
            if bnd[i] <= bnd[i - 1]:
                bnd[i] = bnd[i - 1] + 1

    frame_t = (np.arange(len(lm)) * STFT_HOP + STFT_WIN / 2) / mc.SAMPLE_RATE
    for i, n in enumerate(notes):
        s_f = int(bnd[i])
        e_f = int(bnd[i + 1]) if i + 1 < n_notes else s_f + 1
        n["t_start"] = float(frame_t[min(s_f, len(lm) - 1)])
        n["t_end"] = float(frame_t[min(max(e_f - 1, s_f), len(lm) - 1)])
        seg = prefix[i, min(e_f, len(lm))] - prefix[i, min(s_f, len(lm))]
        n["fit"] = float(seg / max(e_f - s_f, 1))

    fits = np.array([n["fit"] for n in notes])
    print(f"[s04] 逐音拟合：均值 {fits.mean():.4f} 中位 {np.median(fits):.4f} "
          f"最低 {fits.min():.4f}")

    mc.write_json(mc.WORK_DIR / "timeline.json", {
        "t0": t0, "tempo": tempo, "total_beats": total_beats,
        "fit_mean": float(fits.mean()), "notes": notes,
    })

    csv_path = mc.WORK_DIR / "校准表.csv"
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["序号", "行", "级数", "音名", "谱面X(px)", "开始(秒)", "结束(秒)",
                    "拍数", "拟合度", "人工修正开始", "人工修正结束", "备注"])
        for n in notes:
            w.writerow([n["idx"], n["row"], n["degree"], n["name"], int(n["x"]),
                        round(n["t_start"], 3), round(n["t_end"], 3), n["beats"],
                        round(n["fit"], 3), "", "", ""])
    print(f"[s04] → {csv_path}")
    for n in notes[:20]:
        print(f"   #{n['idx']:>3} 行{n['row']} {n['name']:>4} "
              f"{n['t_start']:>7.3f}→{n['t_end']:>7.3f}s 拟合 {n['fit']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
