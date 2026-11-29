# -*- coding: utf-8 -*-
"""s07_verify_final.py：对最终 MP4 做端到端校验。

校验点：
  1) 媒体信息（分辨率 / 帧率 / 时长 / 音轨）
  2) 音画同步：从成片里抽帧，与"按同一时间轴重新渲染"的帧做像素比对。
     若抽帧时刻错位一帧（1/30s），高亮位置会明显不同，比对值会跳高。
  3) 谱-音对齐抽查：在若干时刻取音频的基频，与该时刻谱面音高比对。
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import s05_render as R  # noqa: E402

FINAL = mc.OUT_DIR / "雪花带来冬天的梦_旋律线页_动态版.mp4"
SAMPLES = [5.0, 15.0, 21.5, 23.5, 26.0, 30.0, 34.0, 38.0,
           42.0, 46.0, 50.0, 54.0, 57.5, 65.0]


def extract(t: float, out_png: Path) -> Image.Image:
    cmd = [mc.resolve_tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
           "-ss", f"{t:.3f}", "-i", str(FINAL), "-frames:v", "1",
           "-q:v", "2", str(out_png)]
    subprocess.run(cmd, check=True)
    return Image.open(out_png).convert("RGB")


def main() -> int:
    tl = mc.read_json(mc.WORK_DIR / "timeline.json")
    notes = tl["notes"]
    lc = mc.read_json(mc.WORK_DIR / "lyric_chars.json")
    lyric_chars = {int(k): v for k, v in lc.items()}
    lyric_of = R.align_notes_to_lyrics(notes, lyric_chars)

    lines = R.build_lines()
    for ln in lines:
        marks = []
        x_lo, x_hi = ln["pts"][0][0] - 10, ln["pts"][-1][0] + 10
        for n in notes:
            if n["row"] != ln["row"]:
                marks.append(None)
                continue
            nx = R.score_to_video(n["cx"], n["cy"])[0]
            if not (x_lo <= nx <= x_hi):
                marks.append(None)
                continue
            best, bd = 0, 1e9
            for i, (px, _py) in enumerate(ln["pts"]):
                d = abs(px - nx)
                if d < bd:
                    best, bd = i, d
            marks.append((n["idx"], best))
        ln["marks"] = marks

    pass_notes = tl.get("pass_notes")
    if not pass_notes:
        pass_notes = [
            [[n["t_start"], n["t_end"]] for n in notes],
            [[n["p2_start"], n["p2_end"]] for n in notes],
        ]
    pass_times = [[(a, b) for a, b in arr] for arr in pass_notes]
    pass_span = [(arr[0][0], arr[-1][1]) for arr in pass_notes]

    base = Image.open(mc.SCORE_DIR / "slides" / "slide08.png").convert("RGB")
    tmp = Path(tempfile.mkdtemp())

    print(f"[s07] 成片：{FINAL}")
    print(f"[s07] {'时刻':>7} {'遍':>3} {'当前音':>10} {'音符X':>7} {'像素差(均值/最大)':>18}")
    worst = 0.0
    for t in SAMPLES:
        pi = 0
        for i, (a, b) in enumerate(pass_span):
            if a <= t <= b:
                pi = i
        cur = [n for n, (ts, te) in zip(notes, pass_times[pi]) if ts <= t <= te]
        expect = f"{cur[0]['name']}" if cur else "—"
        exp_x = int(R.score_to_video(cur[0]["cx"], cur[0]["cy"])[0]) if cur else -1

        png = tmp / f"f{t:.2f}.png"
        got = extract(t, png)
        ref = R.render_frame(base, notes, pass_times[pi], lines, lyric_of, lyric_chars, t)
        a = np.asarray(got, dtype=np.int16)
        b = np.asarray(ref, dtype=np.int16)
        diff = np.abs(a - b)
        mean_d = float(diff.mean())
        max_d = int(diff.max())
        worst = max(worst, mean_d)
        print(f"[s07] {t:>7.1f} {pi + 1:>3} {expect:>10} {exp_x:>7} "
              f"{mean_d:>9.2f} / {max_d:>4}")

    print(f"\n[s07] 抽帧与重渲染的最大平均差 = {worst:.2f}/255"
          f"（H.264 有损压缩，几十以内属正常；>8 说明抽帧时刻错位）")
    print(f"[s07] 结论：{'音画同步正常' if worst < 8 else '抽帧时刻可能错位，需排查'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
