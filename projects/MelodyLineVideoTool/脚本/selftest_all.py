# -*- coding: utf-8 -*-
"""一键自检：跑完读谱 / 对位 / 渲染三项回归。

用法：python 脚本/selftest_all.py
退出码 0 = 全过；非 0 = 有回归。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = [
    ("读谱", "selftest_read.py"),
    ("对位", "selftest_align.py"),
    ("渲染", "selftest_render.py"),
]


def main() -> int:
    failed = []
    for name, script in STEPS:
        print(f"\n{'=' * 70}\n== {name} 回归（{script}）\n{'=' * 70}")
        proc = subprocess.run([sys.executable, str(HERE / script)])
        if proc.returncode != 0:
            failed.append(name)
    print(f"\n{'=' * 70}")
    if failed:
        print("自检未通过：" + "、".join(failed))
        return 1
    print("自检全部通过 ✅")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
