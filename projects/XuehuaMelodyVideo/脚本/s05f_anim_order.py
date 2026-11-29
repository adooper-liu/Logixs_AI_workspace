# -*- coding: utf-8 -*-
"""s05f：把第 8 页动画的 shape_id 映射成形状名，按时间顺序列出。

原作者的擦除动画顺序 = 设计者心里"从哪一行画到哪一行"的顺序，
这是判定"曲线属于哪一行"最权威的依据。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

shapes = mc.read_json(mc.WORK_DIR / "slide8_shapes.json")
print("[s05f] shapes 字段：", sorted(shapes[0].keys()))

by_id = {}
for s in shapes:
    sid = s.get("id") or s.get("shape_id")
    if sid is not None:
        by_id[str(sid)] = s.get("name")

timing = mc.read_json(mc.WORK_DIR / "slide8_timing.json")
print("\n[s05f] 动画目标按时间顺序：")
for node in timing:
    if node.get("depth") != 4:
        continue
    tgts = [b for b in node.get("behaviors", []) if b.get("kind") == "spTgt"]
    if not tgts:
        continue
    names = []
    for b in tgts:
        sid = str(b.get("shape_id"))
        nm = by_id.get(sid, f"?id{sid}")
        names.append(f"{nm}(id{sid})")
    # 找该节点的起始延迟（沿父链累加）
    delay = node.get("delay_ms") or 0
    par = node.get("parent")
    chain = []
    while par:
        for nd in timing:
            if nd.get("node_id") == par:
                chain.append(nd)
                par = nd.get("parent")
                break
        else:
            break
    for nd in reversed(chain):
        d = nd.get("delay_ms")
        if isinstance(d, int):
            delay += d
    dur = next((b.get("ms") for b in node.get("behaviors", []) if b.get("kind") == "dur"), None)
    print(f"  t={delay/1000:6.2f}s  dur={dur}ms  {', '.join(names)}")
