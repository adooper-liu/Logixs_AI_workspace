# -*- coding: utf-8 -*-
"""端到端流水线：课件 + 范唱音频 → MP4 + 校对表 + 标注图。

默认行为：**直出**（一条命令出片）。
``--review`` 开关：先只出校对表和标注图，人确认后再出片（"先校对后出片"）。
"""
from __future__ import annotations

import json
from pathlib import Path

from . import config as C
from . import align as align_mod
from . import mux as mux_mod
from . import review as review_mod
from . import score_read
from . import slide_export
from .utils import decode_audio_to_wav, wav_duration, write_json


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------- 挑页
def pick_melody_slide(unpacked: Path, slide_no: int | None = None) -> int:
    """挑出"乐谱页"（整页谱面 + 彩色旋律曲线）。"""
    if slide_no is not None:
        return int(slide_no)
    from . import pptx_parse
    ranked = pptx_parse.melody_slide_candidates(unpacked)
    if not ranked:
        raise RuntimeError("没找到任何页面")
    best = ranked[0]
    _log(f"[选页] 候选得分（取最高的）:")
    for r in ranked[:5]:
        _log(f"   第{r['slide_no']:>2}页 得分 {r['score']:>6} "
             f"曲线{r['curves']} 大图{r['big_pics']}")
    _log(f"[选页] 选定第 {best['slide_no']} 页")
    return int(best["slide_no"])


# ---------------------------------------------------------------- 主流程
def build(pptx_path: Path | str, audio_path: Path | str, out_dir: Path | str,
          slide_no: int | None = None,
          review_only: bool = False,
          do_render: bool = True,
          key_override: int | None = None,
          fix_durations: bool = False,
          tempo_range=C.ALIGN_TEMPO_RANGE,
          t0_range=C.ALIGN_T0_SEARCH,
          log=_log) -> dict:
    """跑完整条流水线，返回产物路径清单。"""
    from . import pptx_parse

    pptx_path = Path(pptx_path)
    audio_path = Path(audio_path)
    out_dir = Path(out_dir)
    work = out_dir / "work"
    work.mkdir(parents=True, exist_ok=True)

    # ---- 1. 拆课件、挑页 ----
    unpacked = work / "pptx_unpacked"
    pptx_parse.unpack(pptx_path, unpacked)
    slide = pick_melody_slide(unpacked, slide_no)
    slide_data = pptx_parse.parse_slide(unpacked, slide)
    slide_w, slide_h = pptx_parse.slide_size_cm(unpacked)

    # ---- 2. 谱面大图 ----
    # 不能只按面积挑：整页背景图比谱面大图还大。逐张试读，谁真能读出简谱谁就是。
    from PIL import Image
    from .render import Geometry
    cands = pptx_parse.score_image_candidates(slide_data, unpacked)
    if not cands:
        raise RuntimeError(f"第 {slide} 页没找到图片")
    score_png = work / "score_raw.png"
    score = None
    img_info = None
    for cand in cands:
        score_png.write_bytes(Path(cand["path"]).read_bytes())
        try:
            probe = score_read.read_score(score_png)
        except Exception:
            continue
        if not probe["rows"]:
            continue
        n_notes = sum(len(r["notes"]) for r in probe["rows"])
        if n_notes < 3:
            continue
        score, img_info = probe, cand
        break
    if score is None:
        raise RuntimeError(f"第 {slide} 页的任何图片都没读出简谱（试了 {len(cands)} 张）")
    with Image.open(score_png) as im:
        img_w, img_h = im.size
    geom = Geometry(slide_w, slide_h,
                     img_info["x_cm"], img_info["y_cm"],
                     img_info["w_cm"], img_info["h_cm"], img_w, img_h)
    _log(f"[谱面] {img_info['path'].name} {img_w}x{img_h}，"
         f"页面位置 ({img_info['x_cm']},{img_info['y_cm']})cm "
         f"尺寸 {img_info['w_cm']}x{img_info['h_cm']}cm，"
         f"字符尺度 {score['image']['scale_h']:.0f}px")

    # ---- 3. 读谱 ----
    for r in score["rows"]:
        _log(f"[读谱] 第{r['row']}行 {len(r['notes'])} 音，"
             f"合计 {sum(c['beats'] + c['dash_after'] for c in r['notes']):.2f} 拍")
    write_json(work / "score.json", score)

    # ---- 4. 对位 ----
    # 音频先解到 work 目录（别在素材旁边落文件），后续都用这份 wav
    wav_path = work / "audio_44k.wav"
    if audio_path.suffix.lower() == ".wav":
        wav_path = audio_path
    else:
        decode_audio_to_wav(audio_path, wav_path)
    al = align_mod.align_score(score, wav_path, tonic=key_override,
                                fix_durations=fix_durations,
                                tempo_range=tempo_range, t0_range=t0_range, log=log)
    write_json(work / "timeline.json", al)

    # ---- 5. 旋律线 → 行 ----
    from .render import assign_curves_to_rows
    curves = pptx_parse.curves_of(slide_data)
    notes_by_row = {}
    for r in score["rows"]:
        notes_by_row[r["row"]] = [
            {"cx": c["cx"], "cy": c["cy"],
             "midi": next(n["midi"] for n in al["notes"]
                          if n["row"] == r["row"] and n["comp"] == c["comp"])}
            for c in r["notes"]]
    cv_list = [{"name": c["name"],
                "pts": [(x, y) for x, y in c["polyline"]]} for c in curves]
    for c in cv_list:
        c["pts"] = [geom.cm_to_video(x, y) for x, y in c["pts"]]
    lines = assign_curves_to_rows(cv_list, score["rows"], geom, notes_by_row)
    for ln in lines:
        _log(f"[旋律线] {ln['name']} → 第{ln['row']}行 "
             f"(覆盖 {ln['cover']:.0%}，轮廓相关 {ln['corr']:+.2f}，"
             f"垂直距离 {ln['vdist']:.2f}cm)")

    # ---- 6. 校对产物 ----
    csv_path = out_dir / "校准表.csv"
    review_mod.export_calibration(al, csv_path)
    ann_path = out_dir / "谱面标注.png"
    review_mod.export_annotated(score, al, score_png, ann_path)
    _log(f"[校对] 校对表 → {csv_path}")
    _log(f"[校对] 标注图 → {ann_path}")

    result = {"score": score, "align": al, "lines": lines, "geom": geom,
              "slide_no": slide, "csv": csv_path, "annotated": ann_path,
              "work": work}

    if review_only or not do_render:
        _log("[流水线] 只出校对产物（--review 模式）")
        return result

    # ---- 7. 导底图 ----
    base_png = work / f"slide{slide:02d}.png"
    if not base_png.exists():
        slide_export.export_slide_png(pptx_path, slide, base_png)
    _log(f"[底图] {base_png}")

    # ---- 8. 渲染 + 合成 ----
    from .render import render_video
    dur = wav_duration(wav_path)
    video_only = work / "video_only.mp4"
    render_video(base_png, video_only, al["notes"], lines,
                 score["lyric_chars"], geom, dur, log=log)

    out_mp4 = out_dir / f"{pptx_path.stem}_旋律线页_动态版.mp4"
    mux_mod.mux(video_only, wav_path, out_mp4)
    _log(f"[成片] {out_mp4}")

    result["video"] = video_only
    result["mp4"] = out_mp4
    return result
