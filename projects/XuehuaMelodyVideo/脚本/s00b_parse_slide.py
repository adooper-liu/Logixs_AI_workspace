# -*- coding: utf-8 -*-
"""s00b：解析 PPTX slide 的形状矢量路径与动画时间轴。

产出：
    产出/work/slide8_shapes.json   形状清单（custGeom 曲线已展平为折线，EMU→cm）
    产出/work/slide8_timing.json    动画时间轴
    产出/work/slide8_timing.txt     人读版时间轴
"""
from __future__ import annotations

import sys
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
}
EMU_PER_CM = 360000.0
BEZIER_STEPS = 14


def to_ms(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def load_theme_colors() -> dict[str, str]:
    """从 theme1.xml 取 accent1..6 与 dk1/lt1 的 RGB。"""
    path = mc.WORK_DIR / "pptx_x" / "ppt" / "theme" / "theme1.xml"
    if not path.is_file():
        return {}
    root = ET.parse(path).getroot()
    scheme = root.find(".//a:clrScheme", NS)
    out: dict[str, str] = {}
    if scheme is None:
        return out
    for child in scheme:
        name = child.tag.split("}")[1]
        srgb = child.find("a:srgbClr", NS)
        if srgb is not None:
            out[name] = srgb.get("val", "")
        else:
            sysc = child.find("a:sysClr", NS)
            if sysc is not None and sysc.get("lastClr"):
                out[name] = sysc.get("lastClr", "")
    return out


def lum_mod(rgb: str, factor: float) -> tuple[int, int, int]:
    r = int(rgb[0:2], 16)
    g = int(rgb[2:4], 16)
    b = int(rgb[4:6], 16)
    # DrawingML lumMod：对 HSL 的 L 通道乘系数
    import colorsys
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    l = min(1.0, max(0.0, l * factor))
    r2, g2, b2 = colorsys.hls_to_rgb(h, l, s)
    return int(r2 * 255), int(g2 * 255), int(b2 * 255)


def parse_path(sp_pr: ET.Element, x: int, y: int, w: int, h: int, theme: dict[str, str]):
    """custGeom → 展平后的折线点列（slide 绝对坐标，cm）与线条颜色。"""
    cust = sp_pr.find(".//a:custGeom", NS)
    if cust is None:
        return None
    path_el = cust.find("a:pathLst/a:path", NS)
    if path_el is None:
        return None
    pw = float(path_el.get("w", "1"))
    ph = float(path_el.get("h", "1"))
    sx = w / pw if pw else 0
    sy = h / ph if ph else 0

    def to_cm(px: float, py: float) -> tuple[float, float]:
        return (round((x + px * sx) / EMU_PER_CM, 3), round((y + py * sy) / EMU_PER_CM, 3))

    poly: list[tuple[float, float]] = []
    cur = (0.0, 0.0)
    for node in path_el:
        tag = node.tag.split("}")[1]
        pts = node.findall("a:pt", NS)
        coords = [(float(p.get("x", "0")), float(p.get("y", "0"))) for p in pts]
        if tag == "moveTo" and coords:
            cur = coords[0]
            poly.append(to_cm(*cur))
        elif tag == "lnTo" and coords:
            cur = coords[0]
            poly.append(to_cm(*cur))
        elif tag == "cubicBezTo" and len(coords) == 3:
            c1, c2, end = coords
            for k in range(1, BEZIER_STEPS + 1):
                t = k / BEZIER_STEPS
                mt = 1 - t
                bx = (mt ** 3 * cur[0] + 3 * mt ** 2 * t * c1[0]
                      + 3 * mt * t ** 2 * c2[0] + t ** 3 * end[0])
                by = (mt ** 3 * cur[1] + 3 * mt ** 2 * t * c1[1]
                      + 3 * mt * t ** 2 * c2[1] + t ** 3 * end[1])
                poly.append(to_cm(bx, by))
            cur = end

    color = None
    ln_ref = sp_pr.getparent() if hasattr(sp_pr, "getparent") else None
    return {"polyline": poly, "color": color}


def shape_info(sp: ET.Element, theme: dict[str, str]):
    nv = sp.find(".//p:cNvPr", NS)
    if nv is None:
        return None
    sid = nv.get("id")
    name = nv.get("name", "")
    xfrm = sp.find(".//a:xfrm", NS)
    x = y = w = h = 0
    if xfrm is not None:
        off = xfrm.find("a:off", NS)
        ext = xfrm.find("a:ext", NS)
        if off is not None:
            x, y = int(off.get("x", "0")), int(off.get("y", "0"))
        if ext is not None:
            w, h = int(ext.get("cx", "0")), int(ext.get("cy", "0"))
    geom = None
    sp_pr = sp.find("p:spPr", NS)
    if sp_pr is None:
        sp_pr = sp.find("p:grpSpPr", NS)
    path_el = None
    color = None
    if sp_pr is not None:
        pg = sp_pr.find("a:prstGeom", NS)
        if pg is not None:
            geom = pg.get("prst")
        path_el = parse_path(sp_pr, x, y, w, h, theme)
        # 线条颜色：优先 spPr 里的 srgbClr，其次主题 lnRef
        clr = sp_pr.find(".//a:ln/a:solidFill/a:srgbClr", NS)
        if clr is not None:
            color = "#" + clr.get("val", "000000")
        else:
            style = sp.find("p:style", NS)
            if style is not None:
                ref = style.find("a:lnRef/a:schemeClr", NS)
                if ref is not None and theme:
                    base = theme.get(ref.get("val", ""), "4472C4")
                    mod = ref.find("a:lumMod", NS)
                    factor = int(mod.get("val", "100000")) / 100000 if mod is not None else 1.0
                    r, g, b = lum_mod(base, factor)
                    color = f"#{r:02X}{g:02X}{b:02X}"
    return {
        "id": sid, "name": name, "geom": geom,
        "x_cm": round(x / EMU_PER_CM, 3), "y_cm": round(y / EMU_PER_CM, 3),
        "w_cm": round(w / EMU_PER_CM, 3), "h_cm": round(h / EMU_PER_CM, 3),
        "line_color": color,
        "polyline": path_el["polyline"] if path_el else None,
    }


BEHAVIOR_TAGS = ("set", "anim", "animMotion", "animEffect", "animRot",
                 "animScale", "cmd", "audio", "video", "audioFile", "videoFile")


def _collect_from(el: ET.Element, out: list[dict]) -> None:
    for beh in el:
        btag = beh.tag.split("}")[1]
        if btag in ("par", "seq"):
            continue
        if btag in BEHAVIOR_TAGS:
            for tgt in beh.findall(".//p:tgtEl/p:spTgt", NS):
                out.append({"kind": "spTgt", "shape_id": tgt.get("spid")})
            for attr in beh.findall(".//p:attrNameLst/p:attrName", NS):
                out.append({"kind": "attr", "name": (attr.text or "").strip()})
            for cmd in beh.findall(".//p:cmd", NS):
                out.append({"kind": "cmd", "cmd": cmd.get("cmd", ""),
                            "name": cmd.get("name", "")})
            if btag in ("audio", "video", "audioFile", "videoFile"):
                out.append({"kind": "media", "tag": btag})
            ctn = beh.find(".//p:cTn", NS)
            if ctn is not None and ctn.get("dur") not in (None, "indefinite"):
                out.append({"kind": "dur", "ms": to_ms(ctn.get("dur"))})
        elif btag not in ("extLst", "cond"):
            _collect_from(beh, out)


def collect_behaviors(tn: ET.Element) -> list[dict]:
    out: list[dict] = []
    _collect_from(tn, out)
    return out


def walk_timing(node: ET.Element, depth: int, out: list, parent_id: str = "") -> None:
    for child in node:
        tag = child.tag.split("}")[1]
        if tag == "tnLst":
            walk_timing(child, depth, out, parent_id)
            continue
        if tag in ("cond", "extLst"):
            continue
        tn = child.find("p:cTn", NS)
        if tn is None:
            continue
        nid = tn.get("id", "")
        node_type = tn.get("nodeType", "")

        delay = 0
        st = tn.find("p:stCondLst/p:cond", NS)
        if st is None:
            st = tn.find("p:stCond", NS)
        if st is not None:
            delay = to_ms(st.get("delay")) or 0
        dur = None
        dur_el = tn.find("p:childTnLst/p:seq/p:cTn/p:stCond", NS)
        if dur_el is None:
            dur_el = tn.find("p:stCondLst/p:cond", NS)
        if dur_el is not None:
            dur = to_ms(dur_el.get("delay"))

        out.append({
            "depth": depth, "tag": tag, "node_id": nid, "node_type": node_type,
            "delay_ms": delay, "duration_ms": dur,
            "parent": parent_id, "behaviors": collect_behaviors(tn),
        })
        sub = tn.find("p:childTnLst", NS)
        if sub is not None:
            walk_timing(sub, depth + 1, out, nid)


def main() -> int:
    mc.ensure_dirs()
    src = mc.WORK_DIR / "pptx_x" / "ppt" / "slides" / "slide8.xml"
    if not src.is_file():
        print(f"找不到 {src}，先解压 pptx")
        return 1
    theme = load_theme_colors()
    root = ET.parse(src).getroot()

    spTree = root.find(".//p:cSld/p:spTree", NS)
    shapes = []
    for el in spTree:
        if el.tag.split("}")[1] in ("sp", "pic", "grpSp", "graphicFrame"):
            info = shape_info(el, theme)
            if info:
                shapes.append(info)

    timing = root.find("p:timing", NS)
    nodes: list = []
    if timing is not None:
        walk_timing(timing, 0, nodes)

    mc.write_json(mc.WORK_DIR / "slide8_shapes.json", shapes)
    mc.write_json(mc.WORK_DIR / "slide8_timing.json", nodes)

    name_by_id = {s["id"]: s["name"] for s in shapes}
    lines = ["形状清单："]
    for s in shapes:
        npts = len(s["polyline"]) if s["polyline"] else 0
        lines.append(
            f"  id={s['id']:>3} {s['name'][:24]:<26} {str(s['geom'] or ''):<10} "
            f"({s['x_cm']},{s['y_cm']}) {s['w_cm']}x{s['h_cm']}cm 色={s['line_color']} "
            f"{'折线' if s['polyline'] else ''}({npts}点)"
        )
    lines.append("")
    lines.append(f"动画时间轴节点数：{len(nodes)}")
    for n in nodes:
        tgt = ""
        for b in n["behaviors"]:
            if b["kind"] == "spTgt":
                tgt = f" -> {name_by_id.get(b['shape_id'], b['shape_id'])}"
            elif b["kind"] == "cmd":
                tgt = f" [cmd {b.get('cmd', '')} {b.get('name', '')}]"
            elif b["kind"] == "cond":
                tgt = f" [evt {b.get('evt', '')} delay={b.get('delay')}]"
            elif b["kind"] == "media":
                tgt = f" [MEDIA {b.get('tag', '')}]"
            elif b["kind"] == "attr":
                tgt = f" [attr {b.get('name', '')}]"
        lines.append(
            f"  {'  ' * n['depth']}{n['tag']:<6} id={n['node_id']:<5} type={n['node_type']:<10} "
            f"delay={n['delay_ms']} dur={n['duration_ms']}{tgt}"
        )
    out = mc.WORK_DIR / "slide8_timing.txt"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"\n[解析] → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
