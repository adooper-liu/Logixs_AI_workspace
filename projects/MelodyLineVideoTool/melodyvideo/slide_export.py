# -*- coding: utf-8 -*-
"""导出课件底图：调 PowerPoint COM 把乐谱页导成 1920x1080 PNG。

为什么必须用 PowerPoint 导出
----------------------------
课件页面里有插画、艺术字、渐变、遮罩，自己用代码重画不可能还原。
而底图必须和原课件**逐像素一致** —— 高亮圈要精确压在简谱数字上。
"""
from __future__ import annotations

import os
from pathlib import Path

from . import config as C


def powerpoint_available() -> bool:
    try:
        import win32com.client  # noqa: F401
    except Exception:
        return False
    return True


def export_slide_png(pptx_path: Path | str, slide_no: int, out_png: Path | str,
                     width: int = C.VIDEO_W, height: int = C.VIDEO_H) -> Path:
    """把第 slide_no 页导成 PNG。"""
    import win32com.client

    pptx_path = Path(pptx_path).resolve()
    out_png = Path(out_png).resolve()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    if out_png.exists():
        out_png.unlink()

    app = win32com.client.Dispatch("PowerPoint.Application")
    pres = None
    try:
        pres = app.Presentations.Open(str(pptx_path), ReadOnly=True,
                                      Untitled=False, WithWindow=False)
        slide = pres.Slides(slide_no)
        slide.Export(str(out_png), "PNG", width, height)
    finally:
        if pres is not None:
            pres.Close()
        app.Quit()
    if not out_png.is_file():
        raise RuntimeError(f"PowerPoint 没导出 {out_png}（检查是否装有 PowerPoint）")
    return out_png


def export_slides(pptx_path: Path | str, slide_nos: list[int],
                  out_dir: Path | str, width: int = C.VIDEO_W,
                  height: int = C.VIDEO_H) -> dict[int, Path]:
    """一次开文档，导出多页。"""
    import win32com.client

    pptx_path = Path(pptx_path).resolve()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    app = win32com.client.Dispatch("PowerPoint.Application")
    pres = None
    out: dict[int, Path] = {}
    try:
        pres = app.Presentations.Open(str(pptx_path), ReadOnly=True,
                                      Untitled=False, WithWindow=False)
        for n in slide_nos:
            dst = out_dir / f"slide{n:02d}.png"
            if dst.exists():
                dst.unlink()
            pres.Slides(n).Export(str(dst.resolve()), "PNG", width, height)
            if dst.is_file():
                out[n] = dst
    finally:
        if pres is not None:
            pres.Close()
        app.Quit()
    return out
