# -*- coding: utf-8 -*-
"""s05b：诊断渲染器的时间映射与旋律线归属。

检查三件事：
  1) timeline.json 里每个音符的 t_start/t_end 分布（是否单调、行内是否连续）
  2) 每行简谱占用的时间区间
  3) 渲染器里"已完成音符"的判定用的是绝对时间还是相对时间（local 混用问题）
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

tl = mc.read_json(mc.WORK_DIR / "timeline.json")
notes = tl["notes"]
t0 = tl["t0"]
tempo = tl["tempo"]

print(f"[diag] t0={t0:.3f}s tempo={tempo:.2f} BPM total_beats={tl.get('total_beats')}")
print(f"[diag] 音符数={len(notes)}  时间跨度 {notes[0]['t_start']:.2f} ~ {notes[-1]['t_end']:.2f}s")

print("\n[diag] 各行音符时间区间：")
for r in (1, 2, 3, 4):
    rn = [n for n in notes if n["row"] == r]
    print(f"  行{r}: n={len(rn):2d}  t_start {rn[0]['t_start']:6.2f}~{rn[-1]['t_start']:6.2f}  "
          f"t_end {rn[-1]['t_end']:6.2f}  beats={sum(n['beats'] for n in rn):.2f}  "
          f"idx {rn[0]['idx']}~{rn[-1]['idx']}")

print("\n[diag] 前 12 个音符：")
for n in notes[:12]:
    print(f"  idx={n['idx']:3d} row={n['row']} {n['name']:>4s} beats={n['beats']:.2f} "
          f"t={n['t_start']:6.2f}~{n['t_end']:6.2f} fit={n.get('fit')}")

print("\n[diag] 行4 前 8 个音符：")
for n in [x for x in notes if x["row"] == 4][:8]:
    print(f"  idx={n['idx']:3d} {n['name']:>4s} beats={n['beats']:.2f} "
          f"t={n['t_start']:6.2f}~{n['t_end']:6.2f} cx={n['cx']:.0f}")

# --- 旋律线信息 ---
print("\n[diag] 旋律线（slide8_shapes.json）：")
import json  # noqa: E402
import s05_render as R  # noqa: E402

shapes = mc.read_json(mc.WORK_DIR / "slide8_shapes.json")
for s in shapes:
    if not s.get("polyline"):
        continue
    pts = s["polyline"]
    vx0 = pts[0][0] / 33.87 * 1920
    vx1 = pts[-1][0] / 33.87 * 1920
    vy = [p[1] / 19.05 * 1080 for p in pts]
    print(f"  {s['name']:>12s}  点数={len(pts):3d}  x {vx0:7.1f}~{vx1:7.1f}px  "
          f"y {min(vy):6.1f}~{max(vy):6.1f}px  首点=({pts[0][0]:.2f},{pts[0][1]:.2f})cm")

# 复现渲染器的判定：done 条件是 notes[nid]['t_start'] - local <= 0
print("\n[diag] 复现渲染器 done 判定（local = t - t0）：")
for t in (14.0, 30.0):
    local = t - t0
    done_idx = [n["idx"] for n in notes if n["t_start"] - local <= 0]
    print(f"  t={t:.0f}s → 已画音符 {len(done_idx)} 个，最后 idx={done_idx[-1] if done_idx else '-'}")
    for r in (1, 2, 3, 4):
        c = [n for n in notes if n["row"] == r and n["t_start"] - local <= 0]
        print(f"      行{r}: {len(c)}/{sum(1 for n in notes if n['row'] == r)}")
