# -*- coding: utf-8 -*-
"""s03v2：谱面音符 ←→ 演唱基频轮廓 对位。

思路（绕开"从谱面图识别时值"这个易错环节）：
  1. 范唱高通 170Hz 去掉伴奏低音，CMND+频谱精修求基频轮廓
  2. 把连续同音高的帧聚成"音高段"（实测约 125 段）
  3. Needleman-Wunsch 序列对齐：谱面 99 个音符 ←→ 音高段，代价为八度容错的半音距离
  4. 一个音高段对应多个音符（连唱/倚音）时按比例切分

产出：产出/work/timeline.json、产出/work/校准表.csv
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import s02_pitch_track as s02  # noqa: E402
import score_notes as sn  # noqa: E402

HIGHPASS = 170
GAP_PENALTY = 1.6
DIST_CAP = 4.0


def build_note_list() -> list[dict]:
    comps = mc.read_json(mc.WORK_DIR / "score_components.json")
    by_row = {r["row"]: r["notes"] for r in comps}
    notes = []
    for row in sorted(sn.ROW_NOTES):
        row_comps = by_row[row]
        for order, (ci, deg, octv, acc) in enumerate(sn.ROW_NOTES[row]):
            c = row_comps[ci]
            midi = sn.note_midi(deg, octv, acc)
            notes.append({
                "idx": len(notes), "row": row, "order": order, "comp": ci,
                "degree": deg, "octave": octv, "acc": acc,
                "midi": midi, "name": sn.note_name(midi),
                "x": c["x"], "y": c["y"], "w": c["w"], "h": c["h"],
                "cx": c["cx"], "cy": c["cy"],
            })
    return notes


def track_f0():
    src = mc.WORK_DIR / "voice_44k.wav"
    hp = mc.WORK_DIR / f"_hp{HIGHPASS}.wav"
    if not hp.is_file():
        mc.run_ffmpeg(["-i", str(src), "-af", f"highpass=f={HIGHPASS},highpass=f={HIGHPASS}",
                       "-ac", "1", "-ar", str(mc.SAMPLE_RATE), "-sample_fmt", "s16", str(hp)])
    x = mc.read_wav_mono(hp)

    F = 1 + max(0, (len(x) - mc.FRAME_LEN) // mc.HOP_LEN)
    idx = np.arange(F) * mc.HOP_LEN
    frames = np.lib.stride_tricks.sliding_window_view(x, mc.FRAME_LEN)[idx]
    frames = (frames - frames.mean(axis=1, keepdims=True)).astype(np.float32)
    frames *= np.hanning(mc.FRAME_LEN).astype(np.float32)
    rms = np.sqrt((frames.astype(np.float64) ** 2).mean(axis=1))

    s02.CMND_THRESHOLD = 0.30
    cmnd, _a, lag_min, _l = s02.compute_cmnd(frames)
    periods, ok = s02.pick_period(cmnd, lag_min)
    f0 = np.zeros(F)
    f0[ok] = (mc.SAMPLE_RATE / np.maximum(periods, 1))[ok]
    f0 = s02.refine_f0_spectral(frames, f0)
    thr = max(float(np.percentile(rms, 20)) * 1.15, 1e-4)
    voiced = ok & (rms > thr) & (f0 >= mc.F0_MIN) & (f0 <= mc.F0_MAX)
    vidx = np.where(voiced)[0]
    if len(vidx):
        f0[vidx] = mc.median_filter_1d(f0[vidx], 5)
    times = (idx + mc.FRAME_LEN / 2) / mc.SAMPLE_RATE
    runs = s02.segment_runs(times, f0, voiced, rms)
    return times, f0, voiced, runs


def pitch_dist(note_midi: int, run_midi: float) -> float:
    """八度容错的半音距离（0~6）。"""
    d = abs(note_midi - run_midi)
    d = min(d, abs(d - 12), abs(d - 24), abs(d - 36))
    return min(d, DIST_CAP)


def align(notes: list[dict], runs: list[dict]) -> list[tuple[int | None, int | None]]:
    """Needleman-Wunsch：返回 [(音符idx或None, 音高段idx或None), ...]。"""
    N, M = len(notes), len(runs)
    INF = 1e18
    D = np.full((N + 1, M + 1), INF)
    B = np.zeros((N + 1, M + 1), dtype=np.int8)
    D[0, 0] = 0.0
    for i in range(1, N + 1):
        D[i, 0] = D[i - 1, 0] + GAP_PENALTY
        B[i, 0] = 1
    for j in range(1, M + 1):
        D[0, j] = D[0, j - 1] + GAP_PENALTY
        B[0, j] = 2
    for i in range(1, N + 1):
        nm = notes[i - 1]["midi"]
        for j in range(1, M + 1):
            sub = D[i - 1, j - 1] + pitch_dist(nm, runs[j - 1]["midi"])
            dele = D[i - 1, j] + GAP_PENALTY
            ins = D[i, j - 1] + GAP_PENALTY
            if sub <= dele and sub <= ins:
                D[i, j] = sub
                B[i, j] = 0
            elif dele <= ins:
                D[i, j] = dele
                B[i, j] = 1
            else:
                D[i, j] = ins
                B[i, j] = 2
    path = []
    i, j = N, M
    while i > 0 or j > 0:
        b = B[i, j]
        if i > 0 and j > 0 and b == 0:
            path.append((i - 1, j - 1))
            i -= 1
            j -= 1
        elif i > 0 and (j == 0 or b == 1):
            path.append((i - 1, None))
            i -= 1
        else:
            path.append((None, j - 1))
            j -= 1
    path.reverse()
    return path


def main() -> int:
    mc.ensure_dirs()
    notes = build_note_list()
    times, f0, voiced, runs = track_f0()
    print(f"[s03v2] 谱面音符 {len(notes)} 个；检出音高段 {len(runs)} 段")
    if not runs:
        print("[s03v2] 没检出音高段")
        return 1

    path = align(notes, runs)
    matched = [p for p in path if p[0] is not None and p[1] is not None]
    print(f"[s03v2] 对齐结果：匹配 {len(matched)}，未匹配音符 "
          f"{sum(1 for p in path if p[0] is not None and p[1] is None)}，"
          f"多余音高段 {sum(1 for p in path if p[0] is None)}")

    # 一个音高段可能对应多个音符（连唱/倚音），按序均分
    assign: dict[int, list[int]] = {}
    for ni, ri in path:
        if ni is not None and ri is not None:
            assign.setdefault(ri, []).append(ni)

    for n in notes:
        n["t_start"] = None
        n["t_end"] = None
        n["fit"] = 0.0

    for ri, nis in assign.items():
        r = runs[ri]
        span = max(r["t1"] - r["t0"], 1e-3)
        for k, ni in enumerate(nis):
            notes[ni]["t_start"] = r["t0"] + span * k / len(nis)
            notes[ni]["t_end"] = r["t0"] + span * (k + 1) / len(nis)
            notes[ni]["fit"] = 1.0 - pitch_dist(notes[ni]["midi"], r["midi"]) / DIST_CAP

    # 未匹配音符：用相邻音符插值补一个时间
    known = [n for n in notes if n["t_start"] is not None]
    for n in notes:
        if n["t_start"] is None:
            before = [m for m in known if m["idx"] < n["idx"]]
            after = [m for m in known if m["idx"] > n["idx"]]
            if before and after:
                b, a = before[-1], after[0]
                w = (n["idx"] - b["idx"]) / max(a["idx"] - b["idx"], 1)
                n["t_start"] = b["t_start"] + w * (a["t_start"] - b["t_start"])
                n["t_end"] = n["t_start"] + 0.15
            elif before:
                n["t_start"] = before[-1]["t_end"]
                n["t_end"] = n["t_start"] + 0.15
            elif after:
                n["t_end"] = after[0]["t_start"]
                n["t_start"] = n["t_end"] - 0.15

    fits = np.array([n["fit"] for n in notes])
    print(f"[s03v2] 拟合度：均值 {fits.mean():.3f}  中位 {np.median(fits):.3f}  "
          f"低于 0.5 的音符 {int((fits < 0.5).sum())} 个")

    mc.write_json(mc.WORK_DIR / "timeline.json", {
        "audio": str(mc.WORK_DIR / "voice_44k.wav"),
        "highpass": HIGHPASS,
        "fit_mean": float(fits.mean()),
        "notes": notes,
    })

    csv_path = mc.WORK_DIR / "校准表.csv"
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["序号", "行", "级数", "音名", "谱面X(px)", "开始(秒)", "结束(秒)",
                    "拟合度", "人工修正开始", "人工修正结束", "备注"])
        for n in notes:
            w.writerow([n["idx"], n["row"], n["degree"], n["name"], int(n["x"]),
                        round(n["t_start"], 3), round(n["t_end"], 3),
                        round(n["fit"], 3), "", "", ""])
    print(f"[s03v2] → {csv_path}")

    print("[s03v2] 前 30 个音符时间：")
    for n in notes[:30]:
        print(f"   #{n['idx']:>3} 行{n['row']} {n['name']:>4} "
              f"{n['t_start']:>7.3f}→{n['t_end']:>7.3f}s  拟合 {n['fit']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
