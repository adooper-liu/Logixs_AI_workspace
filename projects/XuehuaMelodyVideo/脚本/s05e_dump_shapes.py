# -*- coding: utf-8 -*-
"""s05e：列出第 8 页所有形状（类型 + 视频坐标包围盒），查是否有被漏掉的线条。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

shapes = mc.read_json(mc.WORK_DIR / "slide8_shapes.json")
print(f"[s05e] 形状总数 {len(shapes)}")

rows = []
for s in shapes:
    x = s.get("x")
    y = s.get("y")
    w = s.get("w") or s.get("cx") and 0
    # 兼容不同字段
    def g(*keys):
        for k in keys:
            if s.get(k) is not None:
                return s[k]
        return None

    print(f"  {s.get('name')!r:>28s} type={s.get('type')!r:>14s} "
          f"x={s.get('x')} y={s.get('y')} w={s.get('w')} h={s.get('h')} "
          f"polyline={'Y' if s.get('polyline') else '-'}")
