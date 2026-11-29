# -*- coding: utf-8 -*-
"""校对产物：读谱校对表（CSV）+ 谱面标注图。

校对表是"默认直出 + 事后抽查"这套流程的关键 —— 成片先给客户，
同时给一张表，人可以逐行听、逐行看，个别音不对就改表里的时间再重渲那一段。
"""
from __future__ import annotations

import csv
from pathlib import Path

from PIL import Image, ImageDraw

from . import config as C


def export_calibration(align_result: dict, out_csv: Path | str) -> Path:
    """导出逐音校对表。

    列：序号 / 行 / 级数 / 音名 / 谱面X(px) / 开始(秒) / 结束(秒) / 拍数 /
        拟合度 / 人工修正开始 / 人工修正结束 / 备注
    "人工修正"两列留空，是给人填的 —— 填完按新时间重渲即可。
    """
    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    notes = align_result["notes"]
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["序号", "行", "级数", "音名", "八度", "谱面X(px)", "谱面Y(px)",
                    "开始(秒)", "结束(秒)", "拍数", "时值(秒)", "拟合度",
                    "人工修正开始", "人工修正结束", "备注"])
        for n in notes:
            w.writerow([
                n["idx"], n["row"], n["degree"], n["name"], n.get("octave", 0),
                int(n["x"]), int(n["y"]),
                round(n["t_start"], 3), round(n["t_end"], 3),
                n["beats"], round(n["t_end"] - n["t_start"], 3),
                round(n.get("fit", 0.0), 3), "", "", "",
            ])
    return out_csv


def export_annotated(score: dict, align_result: dict, score_png: Path | str,
                     out_png: Path | str) -> Path:
    """把读谱结果画到谱面图上：音符框 + 级数 + 序号 + 时间。"""
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(score_png).convert("RGB")
    dr = ImageDraw.Draw(img)
    notes_by_comp = {(n["row"], n["comp"]): n for n in align_result["notes"]}

    for r in score["rows"]:
        for i, c in enumerate(r["notes"]):
            n = notes_by_comp.get((r["row"], c["comp"]))
            dr.rectangle([c["x"] - 3, c["y"] - 3,
                          c["x"] + c["w"] + 3, c["y"] + c["h"] + 3],
                         outline=(255, 0, 0), width=3)
            dr.text((c["x"], c["y"] - 22), f"{i}:{c['degree']}", fill=(0, 120, 255))
            if n:
                dr.text((c["x"], c["y"] - 40), f"{n['t_start']:.2f}s",
                        fill=(200, 0, 200))
            if c.get("grace"):
                dr.rectangle([c["x"] - 6, c["y"] - 6,
                              c["x"] + c["w"] + 6, c["y"] + c["h"] + 6],
                             outline=(0, 160, 0), width=3)
    for key, cs in score.get("lyric_chars", {}).items():
        for i, c in enumerate(cs):
            dr.rectangle([c["x0"] - 2, c["y0"] - 2, c["x1"] + 2, c["y1"] + 2],
                         outline=(0, 160, 0), width=2)
    img.save(out_png)
    return out_png


def export_contact_sheet(score_png: Path | str, times: list[float],
                         video: Path | str, out_png: Path | str,
                         work_dir: Path | str, log=print) -> Path:
    """从成片里按时间抽帧，拼成一张抽检图。"""
    import subprocess
    from .utils import resolve_tool

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    frames = []
    for i, t in enumerate(times):
        dst = work / f"sheet_{i:02d}.png"
        subprocess.run(
            [resolve_tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
             "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", str(dst)],
            check=True)
        frames.append((t, dst))
    if not frames:
        raise RuntimeError("没有可抽的帧")
    imgs = [(t, Image.open(p).convert("RGB")) for t, p in frames]
    w, h = imgs[0][1].size
    tw = w // 2
    th = h // 2
    cols = 2
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (tw * cols, th * rows), (255, 255, 255))
    dr = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(imgs):
        x = (i % cols) * tw
        y = (i // cols) * th
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
        dr.rectangle([x, y, x + tw - 1, y + th - 1], outline=(0, 0, 0), width=2)
        dr.text((x + 8, y + 6), f"t = {t:.2f}s", fill=(255, 0, 0))
    sheet.save(out_png)
    log(f"[校对] 抽检图 → {out_png}")
    return out_png
