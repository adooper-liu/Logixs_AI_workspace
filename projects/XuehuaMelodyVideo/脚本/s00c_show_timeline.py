# -*- coding: utf-8 -*-
"""查看 slide8 动画时间轴：每个时间节点动了哪个形状、什么属性、持续多久。"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402


def main() -> int:
    w = mc.WORK_DIR
    nodes = json.load(io.open(w / "slide8_timing.json", encoding="utf-8"))
    shapes = json.load(io.open(w / "slide8_shapes.json", encoding="utf-8"))
    nm = {s["id"]: s["name"] for s in shapes}

    grp = 0
    for n in nodes:
        if n["tag"] == "par" and n["depth"] == 3:
            grp = n["delay_ms"]
        tg = [b["shape_id"] for b in n["behaviors"] if b["kind"] == "spTgt"]
        cmds = [(b.get("cmd"), b.get("name")) for b in n["behaviors"] if b["kind"] == "cmd"]
        durs = [b["ms"] for b in n["behaviors"] if b["kind"] == "dur"]
        attrs = [b["name"] for b in n["behaviors"] if b["kind"] == "attr"]
        who = ", ".join(nm.get(t, t) for t in tg)
        if tg or cmds or n["depth"] <= 3:
            print(f"d{n['depth']} id={n['node_id']:<4} grp_delay={grp:<7} dur={durs} "
                  f"attrs={attrs} cmd={cmds} -> {who}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
