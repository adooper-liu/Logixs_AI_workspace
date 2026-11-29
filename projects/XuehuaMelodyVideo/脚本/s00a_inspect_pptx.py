# -*- coding: utf-8 -*-
"""s00a：盘点 PPTX 的每一页与每个形状（只读，不改原文件）。

产出：
    产出/work/pptx_inventory.json
    产出/work/pptx_inventory.txt   人读版
"""
from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

SOURCE_CANDIDATES = [
    mc.ASSET_DIR / "雪花带来冬天的梦（新教材）.pptx",
    Path(r"D:\Logix_Pms\雪花带来冬天的梦（新教材）.pptx"),
]


def pick_source() -> Path:
    for p in SOURCE_CANDIDATES:
        if p.is_file():
            return p
    raise FileNotFoundError("找不到 PPTX")


def emu_to_cm(v) -> float:
    try:
        return round(Emu(int(v)).cm, 2)
    except Exception:
        return -1.0


def main() -> int:
    mc.ensure_dirs()
    src = pick_source()
    prs = Presentation(str(src))
    lines: list[str] = []
    data = {"source": str(src), "slide_w_cm": emu_to_cm(prs.slide_width),
            "slide_h_cm": emu_to_cm(prs.slide_height), "slides": []}
    lines.append(f"文件：{src}")
    lines.append(f"页面尺寸：{data['slide_w_cm']} x {data['slide_h_cm']} cm")
    lines.append(f"总页数：{len(prs.slides)}")
    lines.append("")

    for idx, slide in enumerate(prs.slides, start=1):
        shapes_info = []
        for sh in slide.shapes:
            txt = ""
            if sh.has_text_frame:
                txt = sh.text_frame.text.replace("\n", " / ").strip()
            entry = {
                "name": sh.name,
                "type": str(sh.shape_type),
                "left_cm": emu_to_cm(sh.left), "top_cm": emu_to_cm(sh.top),
                "w_cm": emu_to_cm(sh.width), "h_cm": emu_to_cm(sh.height),
                "text": txt[:400],
                "has_chart": getattr(sh, "has_chart", False),
            }
            # 媒体（插入的音频/视频）
            if sh.shape_type is not None and "MEDIA" in str(sh.shape_type):
                entry["media"] = True
            try:
                if sh.element.tag.endswith("}pic"):
                    entry["picture"] = True
            except Exception:
                pass
            shapes_info.append(entry)
        notes = ""
        try:
            if slide.has_notes_slide:
                notes = slide.notes_slide.notes_text_frame.text.strip()[:300]
        except Exception:
            pass
        data["slides"].append({"index": idx, "shapes": shapes_info, "notes": notes})

        lines.append(f"=== 第 {idx} 页  形状 {len(shapes_info)} 个 ===")
        if notes:
            lines.append(f"  备注：{notes}")
        for s in shapes_info:
            tag = ""
            if s.get("media"):
                tag += " [媒体]"
            if s.get("picture"):
                tag += " [图片]"
            lines.append(
                f"  - {s['name']} | {s['type']}{tag} | "
                f"({s['left_cm']},{s['top_cm']}) {s['w_cm']}x{s['h_cm']}cm | {s['text'][:120]}"
            )
        lines.append("")

    mc.write_json(mc.WORK_DIR / "pptx_inventory.json", data)
    out = mc.WORK_DIR / "pptx_inventory.txt"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:120]))
    print(f"\n[清单] → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
