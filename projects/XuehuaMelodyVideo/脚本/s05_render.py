# -*- coding: utf-8 -*-
"""s05：逐帧渲染「旋律线页」动画（最终版）。

画面构成
--------
底图      PPT 第 8 页导出的 1920x1080 PNG（原样保留，含全部插画与文字）
旋律线    原页上的 7 条贝塞尔曲线，随演唱"擦除式"生长，彗星头停在当前音
音符高亮  当前唱到的简谱数字外圈红橙圆环
歌词高亮  当前唱到的那个字，外圈琥珀色发光框（逐字）

时间轴
------
范唱把整首歌唱了两遍，两遍各自独立对位（见 s04f_two_pass.py）：
    第一遍  t0≈3.65s  96.0 BPM  → 39.3s
    第二遍  t0≈41.70s 96.0 BPM  → 77.3s
每遍都有自己的一套逐音起止时间（t_start/t_end 与 p2_start/p2_end）。

用法：python s05_render.py [--preview]
产出：产出/work/video_only.mp4（视频轨，无声）
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

FPS = 30
W, H = 1920, 1080
SLIDE_W_CM, SLIDE_H_CM = 33.87, 19.05

# 谱面大图在页面上的位置与尺寸（cm）与其原生像素
SCORE_X_CM, SCORE_Y_CM = 4.777, 3.604
SCORE_W_CM, SCORE_H_CM = 25.155, 13.18
SCORE_IMG_W, SCORE_IMG_H = 2825, 1484

# 旋律线 → 所属谱行。由原作者的动画顺序确定（脚本/s05f_anim_order.py）：
#   16s 任意多边形 2 / 20s 任意多边形 4 / 34s 任意多边形 67
#   35s 任意多边形 56 / 39.5s 任意多边形 58 / 44s 任意多边形 59 / 49s 任意多边形 61
# 其中 67 是第 2 行末尾（"3 4" 唱"睡"）的小勾——原课件第 2 行本来就没有整行旋律线，
# 那一行被小青蛙/小甲虫/小刺猬/小狗熊插画占满。
LINE_ROW = {
    "任意多边形 2": 1,
    "任意多边形 4": 1,
    "任意多边形 67": 2,
    "任意多边形 56": 3,
    "任意多边形 58": 3,
    "任意多边形 59": 4,
    "任意多边形 61": 4,
}

GOLD = (255, 214, 64)
NOTE_RING = (255, 96, 64)
LYRIC_RING = (255, 170, 40)
HOLD = 0.16          # 高亮在音符结束后保留的秒数（短音符也看得清）


def score_to_video(px: float, py: float) -> tuple[float, float]:
    cx = SCORE_X_CM + px / SCORE_IMG_W * SCORE_W_CM
    cy = SCORE_Y_CM + py / SCORE_IMG_H * SCORE_H_CM
    return (cx / SLIDE_W_CM * W, cy / SLIDE_H_CM * H)


def cm_to_video(cx: float, cy: float) -> tuple[float, float]:
    return (cx / SLIDE_W_CM * W, cy / SLIDE_H_CM * H)


def clip_by_x(pts: list[tuple[float, float]], x: float):
    """截取折线中 x <= 目标的部分；末端做线性插值，得到精确的笔尖位置。"""
    if not pts:
        return [], None
    if x <= pts[0][0]:
        return [], pts[0]
    out = [pts[0]]
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if x1 <= x:
            out.append(pts[i + 1])
            continue
        if x0 <= x <= x1:
            t = 0.0 if abs(x1 - x0) < 1e-6 else (x - x0) / (x1 - x0)
            tip = (x, y0 + (y1 - y0) * t)
            out.append(tip)
            return out, tip
    return out, pts[-1]


def build_lines() -> list[dict]:
    shapes = mc.read_json(mc.WORK_DIR / "slide8_shapes.json")
    lines = []
    for s in shapes:
        if not s.get("polyline") or s["name"] not in LINE_ROW:
            continue
        pts = [cm_to_video(x, y) for x, y in s["polyline"]]
        lines.append({"name": s["name"], "row": LINE_ROW[s["name"]], "pts": pts})
    return lines


def align_notes_to_lyrics(notes: list[dict], chars: dict[int, list[dict]]) -> dict[int, int]:
    """音符 → 歌词字：按 x 最近匹配，并强制单调（后面的音不会指回前面的字）。

    歌词带里的逗号/句号不参与匹配（is_punct）。
    返回值是"字符在 lyric_chars[row] 原始列表里的下标"。
    """
    out: dict[int, int] = {}
    for row in (1, 2, 3, 4):
        rn = [n for n in notes if n["row"] == row]
        # 保留原始下标：匹配用的是过滤后的序列，但结果要回到原列表取字框
        syl = [(i, c) for i, c in enumerate(chars.get(row, [])) if not c.get("is_punct")]
        if not syl:
            continue
        last = 0
        for n in rn:
            nx = score_to_video(n["cx"], n["cy"])[0]
            best, bd = None, 1e9
            for j, (orig, c) in enumerate(syl):
                if j < last:
                    continue
                vx = score_to_video(c["cx"], c["cy"])[0]
                d = abs(vx - nx)
                if d < bd:
                    best, bd = j, d
            if best is None:
                best = last
            last = best
            out[n["idx"]] = syl[best][0]
    return out


def render_frame(base, notes, times, lines, lyric_of, lyric_chars, t):
    """渲染单帧。times 是当前这一遍的逐音 (start, end)。"""
    frame = base.copy()
    glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gdr = ImageDraw.Draw(glow)

    active = []
    for n, (ts, te) in zip(notes, times):
        if ts <= t <= te:
            active.append((n, 1.0))
        elif te < t <= te + HOLD:
            active.append((n, max(0.0, 1.0 - (t - te) / HOLD)))
    if not active:
        return frame

    # 1) 旋律线生长 + 彗星头
    for ln in lines:
        marks = [m for m in ln["marks"] if m is not None]
        if not marks:
            continue
        done = [(times[nid][0], pos) for nid, pos in marks if times[nid][0] <= t]
        if not done:
            continue
        last_pos = max(done, key=lambda z: z[1])[1]
        head_x = ln["pts"][min(last_pos, len(ln["pts"]) - 1)][0]
        cur = [(n, a) for n, a in active
               if any(nid == n["idx"] for nid, _ in marks)]
        if cur:
            # 取"最近起唱"的那个音（保持高亮的旧音 alpha 较小，不能抢镜）
            n_cur, _ = max(cur, key=lambda z: (z[1], times[z[0]["idx"]][0]))
            head_x = score_to_video(n_cur["cx"], n_cur["cy"])[0]
        pts, tip = clip_by_x(ln["pts"], head_x)
        if len(pts) < 2 or tip is None:
            continue
        gdr.line(pts, fill=GOLD + (150,), width=13, joint="curve")
        gdr.line(pts, fill=(255, 246, 214, 235), width=5, joint="curve")
        r = 13
        gdr.ellipse([tip[0] - r, tip[1] - r, tip[0] + r, tip[1] + r],
                    fill=(255, 255, 235, 245))
        gdr.ellipse([tip[0] - r - 8, tip[1] - r - 8, tip[0] + r + 8, tip[1] + r + 8],
                    outline=GOLD + (170,), width=4)

    # 2) 音符高亮
    for n, a in active:
        if a <= 0.05:
            continue
        vx, vy = score_to_video(n["cx"], n["cy"])
        rw = max(16, n["w"] / SCORE_IMG_W * SCORE_W_CM / SLIDE_W_CM * W * 0.85)
        rh = max(16, n["h"] / SCORE_IMG_H * SCORE_H_CM / SLIDE_H_CM * H * 0.85)
        gdr.ellipse([vx - rw - 5, vy - rh - 5, vx + rw + 5, vy + rh + 5],
                    outline=NOTE_RING + (int(240 * a),), width=5)

    # 3) 歌词逐字高亮
    for n, a in active:
        if a <= 0.05:
            continue
        ci = lyric_of.get(n["idx"])
        if ci is None:
            continue
        c = lyric_chars[n["row"]][ci]
        x0, y0 = score_to_video(c["x0"], c["y0"])
        x1, y1 = score_to_video(c["x1"], c["y1"])
        pad = 5
        box = [x0 - pad, y0 - pad, x1 + pad, y1 + pad]
        gdr.rounded_rectangle(box, radius=9,
                              outline=LYRIC_RING + (int(235 * a),), width=4)

    blurred = glow.filter(ImageFilter.GaussianBlur(9))
    out = Image.alpha_composite(frame.convert("RGBA"), blurred)
    out = Image.alpha_composite(out, glow).convert("RGB")
    return out


def main() -> int:
    mc.ensure_dirs()
    tl = mc.read_json(mc.WORK_DIR / "timeline.json")
    notes = tl["notes"]

    # 每遍各自一套逐音起止时间（timeline.json 的 pass_notes）
    pass_notes = tl.get("pass_notes")
    if not pass_notes:
        pass_notes = [
            [[n["t_start"], n["t_end"]] for n in notes],
            [[n["p2_start"], n["p2_end"]] for n in notes],
        ]
    pass_times = [[(a, b) for a, b in arr] for arr in pass_notes]
    pass_span = [(arr[0][0], arr[-1][1]) for arr in pass_notes]
    for i, (p, sp) in enumerate(zip(tl.get("passes", []), pass_span), 1):
        print(f"[s05] 第{i}遍：起点 {p.get('t0', 0):.2f}s  速度 {p.get('tempo', 0):.1f} BPM  "
              f"覆盖 {sp[0]:.2f}~{sp[1]:.2f}s")

    # ---- 歌词字 ----
    lc = mc.read_json(mc.WORK_DIR / "lyric_chars.json")
    lyric_chars = {int(k): v for k, v in lc.items()}
    for r, cs in lyric_chars.items():
        real = sum(1 for c in cs if not c.get("is_punct"))
        print(f"[s05] 行{r} 歌词字位 {len(cs)} 个（汉字 {real}）")
    lyric_of = align_notes_to_lyrics(notes, lyric_chars)

    # ---- 旋律线 → 音符标记 ----
    lines = build_lines()
    for ln in lines:
        marks = []
        x_lo = ln["pts"][0][0] - 10
        x_hi = ln["pts"][-1][0] + 10
        # 折线必须沿 x 单调递增，否则 clip_by_x 的插值不成立
        nonmono = sum(1 for i in range(len(ln["pts"]) - 1)
                      if ln["pts"][i + 1][0] < ln["pts"][i][0])
        if nonmono:
            print(f"[s05]   ! {ln['name']} 折线非单调（{nonmono} 处回折），已修正")
            fixed = [ln["pts"][0]]
            for p in ln["pts"][1:]:
                if p[0] > fixed[-1][0]:
                    fixed.append(p)
            ln["pts"] = fixed
            x_lo = ln["pts"][0][0] - 10
            x_hi = ln["pts"][-1][0] + 10
        for n in notes:
            if n["row"] != ln["row"]:
                marks.append(None)
                continue
            nx = score_to_video(n["cx"], n["cy"])[0]
            if not (x_lo <= nx <= x_hi):
                marks.append(None)      # 这条线不覆盖该音符
                continue
            best, bd = 0, 1e9
            for i, (px, _py) in enumerate(ln["pts"]):
                d = abs(px - nx)
                if d < bd:
                    best, bd = i, d
            marks.append((n["idx"], best))
        ln["marks"] = marks
        print(f"[s05] 旋律线 {ln['name']} → 行{ln['row']}，"
              f"覆盖 {sum(1 for m in marks if m)} 个音符，"
              f"x {x_lo:.0f}~{x_hi:.0f}px")

    base = Image.open(mc.SCORE_DIR / "slides" / "slide08.png").convert("RGB")
    if base.size != (W, H):
        base = base.resize((W, H), Image.LANCZOS)

    info = mc.read_json(mc.WORK_DIR / "audio_info.json")
    total_sec = info["duration_sec"]
    n_frames = int(total_sec * FPS)

    preview = "--preview" in sys.argv
    if preview:
        pdir = mc.WORK_DIR / "preview"
        pdir.mkdir(parents=True, exist_ok=True)
        for t in (21.3, 23.5, 26.0, 30.0, 34.0, 38.0, 42.0, 46.0, 50.0, 54.0, 57.5):
            pi = 0
            for i, (a, b) in enumerate(pass_span):
                if a <= t <= b:
                    pi = i
            fr = render_frame(base, notes, pass_times[pi], lines, lyric_of, lyric_chars, t)
            fr.save(pdir / f"t{int(round(t * 10)):04d}.png")
        print(f"[s05] 预览 → {pdir}")
        return 0

    print(f"[s05] 渲染 {n_frames} 帧（{total_sec:.1f}s @ {FPS}fps）…")
    ff = subprocess.Popen(
        [mc.resolve_tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         str(mc.WORK_DIR / "video_only.mp4")],
        stdin=subprocess.PIPE)

    for fi in range(n_frames):
        t = fi / FPS
        pi = 0
        for i, (a, b) in enumerate(pass_span):
            if a <= t <= b:
                pi = i
        frame = render_frame(base, notes, pass_times[pi], lines, lyric_of, lyric_chars, t)
        ff.stdin.write(frame.tobytes())
        if fi % 300 == 0:
            print(f"   帧 {fi}/{n_frames}  t={t:.1f}s")

    ff.stdin.close()
    ff.wait()
    print(f"[s05] 视频轨 → {mc.WORK_DIR / 'video_only.mp4'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
