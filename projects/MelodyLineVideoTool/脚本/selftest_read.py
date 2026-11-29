# -*- coding: utf-8 -*-
"""自检：把自动读谱结果与人工读谱真值逐项比对（按音符序列对齐）。

真值来源：XuehuaMelodyVideo/脚本/score_notes.py（人工读谱，仅作回归参照）
用法：python 脚本/selftest_read.py
"""
from __future__ import annotations

import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOL))

from melodyvideo import score_read  # noqa: E402

XUEHUA = Path(r"D:\Logixs_AI_workspace\projects\XuehuaMelodyVideo")
SCORE = XUEHUA / "产出" / "score" / "score_raw.png"
sys.path.insert(0, str(XUEHUA / "脚本"))
import score_notes as sn  # noqa: E402

# 人工表里的倚音（括号内音符）
TRUTH_GRACE = {1: {5, 6, 18, 19}, 2: {5, 6, 12, 13, 19, 20, 27, 28},
               3: {17, 18}, 4: set()}


def main() -> int:
    res = score_read.read_score(SCORE)
    rows = {r["row"]: r for r in res["rows"]}

    total = ok = 0
    all_ok = True
    for row in sorted(rows):
        truth_deg = [d for _c, d, _o, _a in sn.ROW_NOTES[row]]
        got = rows[row]["notes"]
        got_deg = [c["degree"] for c in got]
        print(f"\n行{row}: 自动 {len(got)} 音 / 真值 {len(truth_deg)} 音")
        if len(got) != len(truth_deg):
            all_ok = False
            print(f"   ! 数量不符")
        for i, (g, t) in enumerate(zip(got_deg, truth_deg)):
            total += 1
            if g == t:
                ok += 1
            else:
                all_ok = False
                print(f"   第{i}音 x={got[i]['x']} 自动={g} 期望={t}")
    print(f"\n级数准确率 {ok}/{total} = {ok / max(total, 1):.1%}")

    print("\n=== 倚音组 ===")
    for row in sorted(rows):
        auto = sorted(c["comp"] for c in rows[row]["notes"] if c["grace"])
        truth = sorted(TRUTH_GRACE.get(row, set()))
        # 真值里的 comp 序号里跳过了升号/休止符，人工表序号与自动序号可能差 1
        print(f"行{row}: 自动 {auto} / 真值 {truth}")
        for c in rows[row]["notes"]:
            if c["grace"]:
                print(f"     grace comp{c['comp']} x={c['x']} 级数{c['degree']} "
                      f"下划线{c['underline']}条 → {c['beats']}拍")

    print("\n=== 拍数合计 ===")
    grand = 0.0
    for row in sorted(rows):
        tot = sum(c["beats"] + c["dash_after"] for c in rows[row]["notes"])
        grand += tot
        print(f"行{row}: {tot:.2f} 拍")
    print(f"合计 {grand:.2f} 拍（已验证时间轴为 60.00）")

    print("\n=== 歌词字位 ===")
    for k, v in sorted(res["lyric_chars"].items()):
        real = sum(1 for c in v if not c["is_punct"])
        hs = [c["h"] for c in v]
        print(f"行{k}: 检出 {len(v)} 字形（汉字 {real}）字高 {min(hs) if hs else 0}~{max(hs) if hs else 0}")
    print("\n结论：", "级数全对" if all_ok else "级数有偏差")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
