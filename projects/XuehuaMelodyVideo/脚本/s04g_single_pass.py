# -*- coding: utf-8 -*-
"""s04g：单一演唱段对位（最终版）。

结论（s11/s12/s13 实测）：
  * 范唱只唱**一遍**：22.0s ~ 58.6s，93.5 BPM
  * 0~22s 是器乐前奏（伴奏也在弹同一段旋律，所以旧指标会把前奏误判成演唱）
  * 58.6~77.4s 是伴奏尾奏 + 静音，没有第二遍演唱

判据用「逐音贴合率」：r_i = 该音高在预期时刻的平均能量 / 该音高在全曲
任意等长窗口的最大平均能量。正确对位时逐音 r_i ≈ 1。

流程：
  1) 全局搜 (起点, 速度)，按贴合率取最优
  2) 逐行微调时间偏移（吸收演唱的局部拖腔/抢拍）
  3) 逐音精修边界（±90ms 窗口内找该音高能量峰值）

产出：产出/work/timeline.json
    passes = [{"t0":…, "tempo":…}]
    pass_notes = [[[start, end] × 99]]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
from s04_template_align import build_notes, log_spectrogram, pitch_energy, STFT_HOP  # noqa: E402

REFINE_MS = 90


def main() -> int:
    notes = build_notes()
    cum = [0.0]
    for n in notes:
        cum.append(cum[-1] + n["beats"])
    # 延长线（减时线）占用的拍数要顺延其后所有音的起点。
    # 旧写法只加在下一音上 → 其后所有音的拍位前移，节奏模型错乱
    # （表现为两个音被挤到同一时刻）。
    for i, n in enumerate(notes):
        if n["dash_after"]:
            for j in range(i + 1, len(notes) + 1):
                cum[j] += n["dash_after"]
    beats = np.array(cum[:-1])
    ends_b = np.array(cum[1:])
    total_beats = cum[-1]
    N = np.arange(len(notes))
    n_dash = sum(1 for n in notes if n["dash_after"])
    dash_beats = sum(n["dash_after"] for n in notes)
    print(f"[s04g] 延长线 {n_dash} 处，合计 {dash_beats:.2f} 拍，总拍数 {total_beats:.2f}")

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

    def r_profile(starts: np.ndarray, ends: np.ndarray, sel: np.ndarray | None = None) -> np.ndarray:
        if sel is None:
            sel = np.ones(len(notes), dtype=bool)
        idx = N[sel]
        s = np.clip(np.round(starts * fps).astype(int), 0, nf - 1)
        e = np.clip(np.round(ends * fps).astype(int), 1, nf)
        L = np.maximum(e - s, 1)
        return ((cs[idx, e] - cs[idx, s]) / L) / peak[sel]

    # ---- 1) 全局搜索 ----
    best = (-1.0, 0.0, 0.0)
    for tempo in np.arange(88.0, 100.01, 0.25):
        spb = 60.0 / tempo
        for t0 in np.arange(20.0, 24.01, 0.05):
            st = t0 + beats * spb
            en = t0 + ends_b * spb
            if en[-1] >= dur:
                continue
            r = r_profile(st, en)
            rate = float((r > 0.6).mean())
            if rate > best[0]:
                best = (rate, float(t0), float(tempo))
    rate, t0, tempo = best
    spb = 60.0 / tempo
    print(f"[s04g] 全局：t0={t0:.2f}s  tempo={tempo:.2f} BPM  贴合率 {rate:.2%}  "
          f"覆盖 {t0:.2f}~{t0 + total_beats * spb:.2f}s")

    # ---- 2) 逐行微调（时间偏移 + 行内速度因子）----
    # 演唱有弹性（rubato）：每行的起唱点和行内速度都可能与全局网格有偏差。
    row_shift = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0}
    row_factor = {1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0}
    base_st = t0 + beats * spb
    base_en = t0 + ends_b * spb
    for row in (1, 2, 3, 4):
        sel = np.array([n["row"] == row for n in notes])
        bst, ben = base_st[sel], base_en[sel]
        b0 = float(beats[sel][0])
        bb = (-1.0, 0.0, 1.0)
        for fac in np.arange(0.92, 1.081, 0.005):
            for d in np.arange(-1.5, 1.501, 0.02):
                st = t0 + (beats[sel] - b0) * spb * fac + b0 * spb + d
                en = t0 + (ends_b[sel] - b0) * spb * fac + b0 * spb + d
                r = r_profile(st, en, sel)
                rr = float((r > 0.6).mean())
                if rr > bb[0]:
                    bb = (rr, float(d), float(fac))
        row_shift[row] = bb[1]
        row_factor[row] = bb[2]
        print(f"[s04g] 行{row}：偏移 {bb[1]:+.2f}s  速度×{bb[2]:.3f} → 贴合率 {bb[0]:.2%}")

    # 用逐行参数重算每个音的起止
    for i, n in enumerate(notes):
        row = n["row"]
        b0 = float(beats[[j for j, m in enumerate(notes) if m["row"] == row][0]])
        base_st[i] = t0 + (beats[i] - b0) * spb * row_factor[row] + b0 * spb + row_shift[row]
        base_en[i] = t0 + (ends_b[i] - b0) * spb * row_factor[row] + b0 * spb + row_shift[row]

    # ---- 3) 逐音精修边界 ----
    # 搜索窗口以"模型位置"为中心（固定），下界受前一个音约束、上界受后一个音约束。
    # 早前版本用"已精修的前一个音"做中心，导致误差级联（两个音被挤到同一时刻）。
    span = REFINE_MS / 1000.0 * fps
    center = np.round(base_st * fps).astype(int)
    bnd = center.copy()
    for _ in range(3):
        for i in range(len(notes)):
            lo = max(center[i] - int(span), bnd[i - 1] + 1 if i > 0 else 0)
            hi = min(center[i] + int(span),
                     bnd[i + 1] - 1 if i + 1 < len(notes) else nf - 1,
                     int(round(base_en[i] * fps)) - 1)
            if hi <= lo:
                continue
            cands = np.arange(lo, hi + 1)
            seg = cs[i, cands + 1] - cs[i, cands]
            bnd[i] = int(cands[int(np.argmax(seg))])
        for i in range(1, len(notes)):
            if bnd[i] <= bnd[i - 1]:
                bnd[i] = bnd[i - 1] + 1

    frame_t = (np.arange(nf) * STFT_HOP + 1024.0) / mc.SAMPLE_RATE
    for i, n in enumerate(notes):
        s_f = int(bnd[i])
        e_f = int(round(base_en[i] * fps))
        n["t_start"] = float(frame_t[min(s_f, nf - 1)])
        n["t_end"] = float(frame_t[min(max(e_f - 1, s_f), nf - 1)])
        seg = cs[i, min(e_f, nf)] - cs[i, min(s_f, nf)]
        n["fit"] = float(seg / max(e_f - s_f, 1))

    r = r_profile(np.array([n["t_start"] for n in notes]),
                  np.array([n["t_end"] for n in notes]))
    fits = np.array([n["fit"] for n in notes])
    print(f"\n[s04g] 精修后贴合率 {float((r > 0.6).mean()):.2%}  "
          f"均值 {r.mean():.3f}  逐音拟合均值 {fits.mean():.3f} 中位 {np.median(fits):.3f}")
    for row in (1, 2, 3, 4):
        rp = np.array([r[i] for i, n in enumerate(notes) if n["row"] == row])
        print(f"   行{row}: 贴合率 {float((rp > 0.6).mean()):.0%}  均值 {rp.mean():.3f}")

    mc.write_json(mc.WORK_DIR / "timeline.json", {
        "t0": t0, "tempo": tempo, "total_beats": total_beats,
        "row_shift": row_shift, "row_factor": row_factor,
        "passes": [{"t0": t0, "tempo": tempo, "score": rate}],
        "pass_notes": [[[n["t_start"], n["t_end"]] for n in notes]],
        "fit_mean": float(fits.mean()), "notes": notes,
    })
    print(f"\n[s04g] → {mc.WORK_DIR / 'timeline.json'}")
    print(f"[s04g] 演唱段：{notes[0]['t_start']:.2f}s ~ {notes[-1]['t_end']:.2f}s")
    for n in notes[:8]:
        print(f"   #{n['idx']:>3} 行{n['row']} {n['name']:>4} "
              f"{n['t_start']:>7.3f}→{n['t_end']:>7.3f}s 拟合 {n['fit']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
