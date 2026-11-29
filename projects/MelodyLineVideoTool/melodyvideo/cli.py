# -*- coding: utf-8 -*-
"""命令行入口。

    python -m melodyvideo build 课件.pptx 范唱.mp3 -o 产出
    python -m melodyvideo inspect 课件.pptx          # 看哪一页是乐谱页
    python -m melodyvideo score  课件.pptx           # 只读谱，出标注图
    python -m melodyvideo align  课件.pptx 范唱.mp3   # 只对位，出时间轴
    python -m melodyvideo render 课件.pptx 范唱.mp3   # 只渲染视频轨
    python -m melodyvideo review 产出目录             # 从已有产物出校对表
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import config as C
from . import pipeline


def _cmd_inspect(args) -> int:
    from . import pptx_parse
    unpacked = Path(args.work) / "pptx_unpacked"
    pptx_parse.unpack(args.pptx, unpacked)
    ranked = pptx_parse.melody_slide_candidates(unpacked)
    print(f"课件共 {len(ranked)} 页，乐谱页候选（按得分排序）：")
    for r in ranked[:10]:
        print(f"  第{r['slide_no']:>2}页 得分 {r['score']:>6}  "
              f"曲线{r['curves']} 图片{r['pics']}(大图{r['big_pics']}) "
              f"文字{r['text_len']}")
    return 0


def _cmd_score(args) -> int:
    from . import review as review_mod
    from . import score_read
    from . import pptx_parse
    from .render import Geometry
    unpacked = Path(args.work) / "pptx_unpacked"
    pptx_parse.unpack(args.pptx, unpacked)
    slide = pipeline.pick_melody_slide(unpacked, args.slide)
    sd = pptx_parse.parse_slide(unpacked, slide)
    info = pptx_parse.score_image_of(sd, unpacked)
    if info is None:
        print("没找到谱面大图", file=sys.stderr)
        return 1
    score_png = Path(args.work) / "score_raw.png"
    score_png.parent.mkdir(parents=True, exist_ok=True)
    score_png.write_bytes(Path(info["path"]).read_bytes())
    score = score_read.read_score(score_png)
    for r in score["rows"]:
        print(f"第{r['row']}行 {len(r['notes'])} 音  "
              f"{sum(c['beats'] + c['dash_after'] for c in r['notes']):.2f} 拍")
    ann = Path(args.out) / "谱面标注.png"
    ann.parent.mkdir(parents=True, exist_ok=True)
    review_mod.export_annotated(score, {"notes": []}, score_png, ann)
    print(f"标注图 → {ann}")
    return 0


def _cmd_align(args) -> int:
    from . import align as align_mod
    from . import review as review_mod
    from . import score_read
    from .utils import write_json
    unpacked = Path(args.work) / "pptx_unpacked"
    score_png = Path(args.work) / "score_raw.png"
    if not score_png.exists():
        print("先跑 score 子命令生成谱面图", file=sys.stderr)
        return 1
    score = score_read.read_score(score_png)
    al = align_mod.align_score(score, args.audio, tonic=args.key,
                                fix_durations=args.fix_durations, log=print)
    write_json(Path(args.work) / "timeline.json", al)
    csv_path = Path(args.out) / "校准表.csv"
    review_mod.export_calibration(al, csv_path)
    print(f"时间轴 → {Path(args.work) / 'timeline.json'}")
    print(f"校对表 → {csv_path}")
    return 0


def _cmd_build(args) -> int:
    res = pipeline.build(args.pptx, args.audio, args.out,
                         slide_no=args.slide,
                         review_only=args.review,
                         do_render=not args.no_render,
                         key_override=args.key,
                         fix_durations=args.fix_durations,
                         tempo_range=(args.tempo_min, args.tempo_max),
                         t0_range=(args.t0_min, args.t0_max))
    if "mp4" in res:
        print(f"\n完成：{res['mp4']}")
        print(f"校对表：{res['csv']}")
    return 0


def _cmd_review(args) -> int:
    from . import review as review_mod
    from .utils import read_json
    work = Path(args.work)
    al = read_json(work / "timeline.json")
    score = read_json(work / "score.json")
    csv_path = Path(args.out) / "校准表.csv"
    review_mod.export_calibration(al, csv_path)
    ann = Path(args.out) / "谱面标注.png"
    review_mod.export_annotated(score, al, work / "score_raw.png", ann)
    print(f"校对表 → {csv_path}\n标注图 → {ann}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="melodyvideo",
                                description="简谱课件 → 旋律线页动态视频")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("pptx", help="课件 .pptx")
        sp.add_argument("--work", default=str(C.WORK_ROOT), help="中间产物目录")
        sp.add_argument("--slide", type=int, default=None, help="指定乐谱页页码")
        sp.add_argument("--out", default=str(C.OUT_DIR), help="输出目录")
        sp.add_argument("--fix-durations", action="store_true",
                        help="[实验] 用音频反推时值。实测会把 60 拍改成 51 拍，"
                             "演唱时值受咬字换气影响，本来就和谱面写的不同；"
                             "个别音对不上请用校准表人工改")

    sp = sub.add_parser("inspect", help="看哪一页是乐谱页")
    common(sp)
    sp.set_defaults(func=_cmd_inspect)

    sp = sub.add_parser("score", help="只读谱，出标注图")
    common(sp)
    sp.set_defaults(func=_cmd_score)

    sp = sub.add_parser("align", help="只对位，出时间轴和校对表")
    common(sp)
    sp.add_argument("audio", help="范唱音频")
    sp.add_argument("--key", type=int, default=None, help="指定主音 MIDI")
    sp.set_defaults(func=_cmd_align)

    sp = sub.add_parser("render", help="只渲染视频轨")
    common(sp)
    sp.add_argument("audio", help="范唱音频")
    sp.add_argument("--key", type=int, default=None)
    sp.set_defaults(func=_cmd_build)

    sp = sub.add_parser("build", help="端到端出片")
    common(sp)
    sp.add_argument("audio", help="范唱音频")
    sp.add_argument("--review", action="store_true",
                    help="先校对后出片：只出校对表和标注图，不渲视频")
    sp.add_argument("--no-render", action="store_true", help="只出校对产物")
    sp.add_argument("--key", type=int, default=None, help="指定主音 MIDI")
    sp.add_argument("--tempo-min", type=float, default=C.ALIGN_TEMPO_RANGE[0])
    sp.add_argument("--tempo-max", type=float, default=C.ALIGN_TEMPO_RANGE[1])
    sp.add_argument("--t0-min", type=float, default=C.ALIGN_T0_SEARCH[0])
    sp.add_argument("--t0-max", type=float, default=C.ALIGN_T0_SEARCH[1])
    sp.set_defaults(func=_cmd_build)

    sp = sub.add_parser("review", help="从已有产物重新出校对表")
    sp.add_argument("work", help="work 目录")
    sp.add_argument("--out", default=str(C.OUT_DIR))
    sp.set_defaults(func=_cmd_review)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
