# -*- coding: utf-8 -*-
"""自检：自动对位 vs 源项目已验证时间轴。

用法：python 脚本/selftest_align.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOL))
from melodyvideo import align as al_mod, score_read  # noqa: E402

XUEHUA = Path(r"D:\Logixs_AI_workspace\projects\XuehuaMelodyVideo")
SCORE = XUEHUA / "产出" / "score" / "score_raw.png"
AUDIO = Path(r"D:\Logix_Pms\新范唱：雪花带来冬天的梦.mp3")
WAV = XUEHUA / "产出" / "work" / "voice_44k.wav"


def main() -> int:
    score = score_read.read_score(SCORE)
    res = al_mod.align_score(score, WAV if WAV.is_file() else AUDIO)
    truth = json.loads((XUEHUA / "产出" / "work" / "timeline.json").read_text(encoding="utf-8"))

    print("\n=== 与已验证时间轴对比 ===")
    print(f"t0     自动 {res['t0']:.2f} / 真值 {truth['t0']:.2f}")
    print(f"tempo  自动 {res['tempo']:.2f} / 真值 {truth['tempo']:.2f}")
    print(f"主音   自动 {res['tonic']} / 真值 F4=65")
    print(f"总拍数 自动 {res['total_beats']:.2f} / 真值 {truth['total_beats']:.2f}")
    print(f"行偏移 自动 {res['row_shift']} / 真值 {truth['row_shift']}")
    print(f"行速度 自动 {res['row_factor']} / 真值 {truth['row_factor']}")

    tn = truth["notes"]
    mn = res["notes"]
    diffs = []
    for i, (m, t) in enumerate(zip(mn, tn)):
        diffs.append(abs(m["t_start"] - t["t_start"]))
    diffs = np.array(diffs)
    print(f"\n逐音起唱时刻偏差: 均值 {diffs.mean():.3f}s  中位 {np.median(diffs):.3f}s  "
          f"最大 {diffs.max():.3f}s")
    for thr in (0.05, 0.10, 0.20):
        print(f"   偏差 ≤ {thr:.2f}s 的音符: {(diffs <= thr).sum()}/{len(diffs)} "
              f"= {(diffs <= thr).mean():.1%}")
    worst = np.argsort(-diffs)[:8]
    print("\n偏差最大的音：")
    for i in worst:
        print(f"   #{i} 行{mn[i]['row']} {mn[i]['name']:>4} "
              f"自动 {mn[i]['t_start']:.3f}s / 真值 {tn[i]['t_start']:.3f}s "
              f"差 {mn[i]['t_start']-tn[i]['t_start']:+.3f}s  "
              f"级{mn[i]['degree']} 自动{mn[i]['beats']}拍 真值{tn[i]['beats']}拍")

    print("\n=== 八度比对 ===")
    oc_ok = sum(1 for m, t in zip(mn, tn) if m["octave"] == t["octave"])
    print(f"八度一致 {oc_ok}/{len(tn)}")
    for m, t in zip(mn, tn):
        if m["octave"] != t["octave"]:
            print(f"   #{m['idx']} 行{m['row']} 级{m['degree']} "
                  f"自动 {m['name']}({m['octave']:+d}) / 真值 {t['name']}({t['octave']:+d})")
    return 0


if __name__ == "__main__":
    import numpy as np
    raise SystemExit(main())
