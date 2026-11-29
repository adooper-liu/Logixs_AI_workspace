# -*- coding: utf-8 -*-
"""渲染「旋律线页」动画：逐帧画出随演唱生长的旋律线 + 音符/歌词高亮。

画面构成
--------
底图      PPT 乐谱页导出的 1920x1080 PNG（原样保留，含全部插画与文字）
旋律线    原页上的贝塞尔曲线，随演唱"擦除式"生长，彗星头停在当前音
音符高亮  当前唱到的简谱数字外圈红橙圆环
歌词高亮  当前唱到的那个字，外圈琥珀色发光框（逐字）

坐标换算
--------
谱面大图在页面上的位置/尺寸（cm）由 PPT 解析得到，谱面原图像素 → cm → 视频像素：
    cm  = score_x_cm + px / img_w * score_w_cm
    px  = cm / slide_w_cm * video_w
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import config as C
from .utils import resolve_tool

GOLD = (255, 214, 64)
NOTE_RING = (255, 96, 64)
LYRIC_RING = (255, 170, 40)


# ---------------------------------------------------------------- 坐标
class Geometry:
    """谱面图 ↔ 页面 ↔ 视频 的坐标换算。"""

    def __init__(self, slide_w_cm: float, slide_h_cm: float,
                 score_x_cm: float, score_y_cm: float,
                 score_w_cm: float, score_h_cm: float,
                 img_w: int, img_h: int,
                 video_w: int = C.VIDEO_W, video_h: int = C.VIDEO_H):
        self.slide_w_cm = slide_w_cm
        self.slide_h_cm = slide_h_cm
        self.score_x_cm = score_x_cm
        self.score_y_cm = score_y_cm
        self.score_w_cm = score_w_cm
        self.score_h_cm = score_h_cm
        self.img_w = img_w
        self.img_h = img_h
        self.video_w = video_w
        self.video_h = video_h

    def score_to_cm(self, px: float, py: float) -> tuple[float, float]:
        return (self.score_x_cm + px / self.img_w * self.score_w_cm,
                self.score_y_cm + py / self.img_h * self.score_h_cm)

    def cm_to_video(self, cx: float, cy: float) -> tuple[float, float]:
        return (cx / self.slide_w_cm * self.video_w,
                cy / self.slide_h_cm * self.video_h)

    def score_to_video(self, px: float, py: float) -> tuple[float, float]:
        return self.cm_to_video(*self.score_to_cm(px, py))


# ---------------------------------------------------------------- 旋律线归属
def assign_curves_to_rows(curves: list[dict], rows: list[dict],
                           geom: Geometry, notes_by_row: dict) -> list[dict]:
    """判断每条旋律线画的是哪一行谱。

    三路证据，缺一不可：
      * 横向覆盖：该行有多少音落在曲线的 x 范围内
      * 音高轮廓相关：曲线在音符位置上的高低，与该行音高序列的相关性
      * 垂直距离：曲线就在它所描的那行数字的上方

    只靠"最近的上一行歌词"这类启发式会错位（实测会串行），
    所以这里以音高轮廓相关为主证据。
    """
    out = []
    for cv in curves:
        pts = cv["pts"]                      # 页面 cm 坐标
        vx0, vx1 = min(p[0] for p in pts), max(p[0] for p in pts)
        best = None
        for row in rows:
            rn = notes_by_row.get(row["row"], [])
            if not rn:
                continue
            covered = [n for n in rn
                       if vx0 - 1 <= geom.score_to_video(n["cx"], n["cy"])[0] <= vx1 + 1]
            cover_ratio = len(covered) / len(rn)
            # 音高轮廓相关：曲线 y（视频像素，向下为正）与音高（越高越大）
            corr = 0.0
            if len(covered) >= 3:
                ys, ps = [], []
                for n in covered:
                    nx = geom.score_to_video(n["cx"], n["cy"])[0]
                    y = min(pts, key=lambda p: abs(p[0] - nx))[1]
                    ys.append(geom.cm_to_video(0, y)[1])
                    ps.append(n["midi"])
                if len(set(ps)) > 1:
                    corr = float(np.corrcoef(ys, ps)[0, 1])
            # 垂直距离：曲线就在它所描的那行数字的上方
            # 曲线点与音符都用视频像素，再折回 cm 比较
            px_per_cm = geom.video_h / geom.slide_h_cm
            med_curve_y = float(np.median([p[1] for p in pts]))
            med_note_y = float(np.median([geom.score_to_video(n["cx"], n["cy"])[1]
                                           for n in rn]))
            vdist = abs(med_curve_y - med_note_y) / px_per_cm
            score = cover_ratio * 2.0 + abs(corr) + max(0.0, 1.0 - vdist / 3.0)
            if best is None or score > best[0]:
                best = (score, row["row"], cover_ratio, corr, vdist)
        if best is None:
            continue
        out.append({**cv, "row": best[1], "score": best[0],
                    "cover": best[2], "corr": best[3], "vdist": best[4]})
    return out


# ---------------------------------------------------------------- 折线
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


# ---------------------------------------------------------------- 歌词对位
def align_notes_to_lyrics(notes: list[dict], chars: dict) -> dict[int, int]:
    """音符 → 歌词字：按 x 最近匹配，并强制单调（后面的音不会指回前面的字）。"""
    out: dict[int, int] = {}
    for row in sorted({n["row"] for n in notes}):
        rn = [n for n in notes if n["row"] == row]
        syl = [(i, c) for i, c in enumerate(chars.get(str(row), []))
               if not c.get("is_punct")]
        if not syl:
            continue
        last = 0
        for n in rn:
            nx = n["_vx"]
            best, bd = None, 1e9
            for j, (orig, c) in enumerate(syl):
                if j < last:
                    continue
                d = abs(c["_vx"] - nx)
                if d < bd:
                    best, bd = j, d
            if best is None:
                best = last
            last = best
            out[n["idx"]] = syl[best][0]
    return out


# ---------------------------------------------------------------- 渲染
def render_frame(base: Image.Image, notes: list[dict], times: list[tuple[float, float]],
                 lines: list[dict], lyric_of: dict[int, int],
                 lyric_chars: dict, geom: Geometry, t: float,
                 hold: float = C.HOLD_SECONDS):
    """渲染单帧。times 是当前这一遍的逐音 (start, end)，t 是当前时刻（秒）。"""
    frame = base.copy()
    glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gdr = ImageDraw.Draw(glow)

    active = []
    for n, (ts, te) in zip(notes, times):
        if ts <= t <= te:
            active.append((n, 1.0))
        elif te < t <= te + hold:
            active.append((n, max(0.0, 1.0 - (t - te) / hold)))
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
        cur = [(n, a) for n, a in active if any(nid == n["idx"] for nid, _ in marks)]
        if cur:
            n_cur, _ = max(cur, key=lambda z: (z[1], times[z[0]["idx"]][0]))
            head_x = n_cur["_vx"]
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
        vx, vy = n["_vx"], n["_vy"]
        rw = max(16, n["w"] / geom.img_w * geom.score_w_cm
                 / geom.slide_w_cm * geom.video_w * 0.85)
        rh = max(16, n["h"] / geom.img_h * geom.score_h_cm
                 / geom.slide_h_cm * geom.video_h * 0.85)
        gdr.ellipse([vx - rw - 5, vy - rh - 5, vx + rw + 5, vy + rh + 5],
                    outline=NOTE_RING + (int(240 * a),), width=5)

    # 3) 歌词逐字高亮
    for n, a in active:
        if a <= 0.05:
            continue
        ci = lyric_of.get(n["idx"])
        if ci is None:
            continue
        cs = lyric_chars.get(str(n["row"]))
        if not cs or ci >= len(cs):
            continue
        c = cs[ci]
        x0, y0 = geom.cm_to_video(c["_x0"], c["_y0"])
        x1, y1 = geom.cm_to_video(c["_x1"], c["_y1"])
        pad = 5
        gdr.rounded_rectangle([x0 - pad, y0 - pad, x1 + pad, y1 + pad], radius=9,
                              outline=LYRIC_RING + (int(235 * a),), width=4)

    blurred = glow.filter(ImageFilter.GaussianBlur(9))
    out = Image.alpha_composite(frame.convert("RGBA"), blurred)
    return Image.alpha_composite(out, glow).convert("RGB")


def render_video(base_png: Path | str, out_video: Path | str, notes: list[dict],
                 lines: list[dict], lyric_chars: dict, geom: Geometry,
                 duration_sec: float, fps: int = C.FPS,
                 preview_times: list[float] | None = None,
                 preview_dir: Path | str | None = None,
                 log=print) -> Path:
    """渲染视频轨（无声）。preview_times 非空时只出预览图。"""
    base = Image.open(base_png).convert("RGB")
    if base.size != (geom.video_w, geom.video_h):
        base = base.resize((geom.video_w, geom.video_h), Image.LANCZOS)

    # 音符的屏幕坐标（渲染时反复要用，先算好）
    for n in notes:
        n["_vx"], n["_vy"] = geom.score_to_video(n["cx"], n["cy"])
    for key, cs in lyric_chars.items():
        for c in cs:
            cx0, cy0 = geom.score_to_cm(c["x0"], c["y0"])
            cx1, cy1 = geom.score_to_cm(c["x1"], c["y1"])
            c["_x0"], c["_y0"] = cx0, cy0
            c["_x1"], c["_y1"] = cx1, cy1
            c["_vx"], c["_vy"] = geom.cm_to_video(cx0, cy0)

    lyric_of = align_notes_to_lyrics(notes, lyric_chars)
    times = [(n["t_start"], n["t_end"]) for n in notes]

    # 每条曲线对应到哪些音符（沿折线找最近的点）
    for ln in lines:
        marks = []
        x_lo = ln["pts"][0][0] - 10
        x_hi = ln["pts"][-1][0] + 10
        for n in notes:
            if n["row"] != ln["row"]:
                marks.append(None)
                continue
            if not (x_lo <= n["_vx"] <= x_hi):
                marks.append(None)
                continue
            best, bd = 0, 1e9
            for i, (px, _py) in enumerate(ln["pts"]):
                d = abs(px - n["_vx"])
                if d < bd:
                    best, bd = i, d
            marks.append((n["idx"], best))
        ln["marks"] = marks

    if preview_times:
        pdir = Path(preview_dir)
        pdir.mkdir(parents=True, exist_ok=True)
        for t in preview_times:
            fr = render_frame(base, notes, times, lines, lyric_of, lyric_chars,
                              geom, t)
            fr.save(pdir / f"t{int(round(t * 100)):05d}.png")
        log(f"[渲染] 预览 {len(preview_times)} 张 → {pdir}")
        return pdir

    out_video = Path(out_video)
    out_video.parent.mkdir(parents=True, exist_ok=True)
    n_frames = int(duration_sec * fps)
    log(f"[渲染] {n_frames} 帧（{duration_sec:.1f}s @ {fps}fps）")
    ff = subprocess.Popen(
        [resolve_tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
         "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{geom.video_w}x{geom.video_h}", "-r", str(fps), "-i", "pipe:0",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", str(out_video)],
        stdin=subprocess.PIPE)
    for fi in range(n_frames):
        t = fi / fps
        frame = render_frame(base, notes, times, lines, lyric_of, lyric_chars,
                             geom, t)
        ff.stdin.write(frame.tobytes())
        if fi % 600 == 0:
            log(f"   帧 {fi}/{n_frames}  t={t:.1f}s")
    ff.stdin.close()
    ff.wait()
    log(f"[渲染] 视频轨 → {out_video}")
    return out_video
