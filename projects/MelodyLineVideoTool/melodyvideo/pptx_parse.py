# -*- coding: utf-8 -*-
"""PPTX 解析：解包、页面清单、形状与曲线几何、动画顺序、自动挑页。

不依赖 python-pptx（它对 custGeom 曲线支持差），直接读 OOXML。
"""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from . import config as C

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}


# ---------------------------------------------------------------- 解包
def unpack(pptx_path: Path | str, dest: Path | str) -> Path:
    dest = Path(dest)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(pptx_path) as zf:
        zf.extractall(dest)
    return dest


def slide_numbers(unpacked: Path) -> list[int]:
    d = Path(unpacked) / "ppt" / "slides"
    out = []
    for f in d.glob("slide*.xml"):
        try:
            out.append(int(f.stem.replace("slide", "")))
        except ValueError:
            pass
    return sorted(out)


def slide_size_cm(unpacked: Path) -> tuple[float, float]:
    p = Path(unpacked) / "ppt" / "presentation.xml"
    if not p.is_file():
        return (33.87, 19.05)
    root = ET.parse(p).getroot()
    sz = root.find(".//p:sldSz", NS)
    if sz is None:
        return (33.87, 19.05)
    return (int(sz.get("cx", "0")) / C.EMU_PER_CM,
            int(sz.get("cy", "0")) / C.EMU_PER_CM)


# ---------------------------------------------------------------- 主题色
def load_theme_colors(unpacked: Path) -> dict[str, str]:
    p = Path(unpacked) / "ppt" / "theme" / "theme1.xml"
    if not p.is_file():
        return {}
    root = ET.parse(p).getroot()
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
    import colorsys
    r, g, b = int(rgb[0:2], 16), int(rgb[2:4], 16), int(rgb[4:6], 16)
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    l = min(1.0, max(0.0, l * factor))
    r2, g2, b2 = colorsys.hls_to_rgb(h, l, s)
    return int(r2 * 255), int(g2 * 255), int(b2 * 255)


# ---------------------------------------------------------------- 曲线
def _flatten_custgeom(sp_pr: ET.Element, x: int, y: int, w: int, h: int):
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

    def to_cm(px: float, py: float):
        return (round((x + px * sx) / C.EMU_PER_CM, 3),
                round((y + py * sy) / C.EMU_PER_CM, 3))

    poly: list[tuple[float, float]] = []
    cur = (0.0, 0.0)
    for node in path_el:
        tag = node.tag.split("}")[1]
        coords = [(float(p.get("x", "0")), float(p.get("y", "0")))
                  for p in node.findall("a:pt", NS)]
        if tag in ("moveTo", "lnTo") and coords:
            cur = coords[0]
            poly.append(to_cm(*cur))
        elif tag == "cubicBezTo" and len(coords) == 3:
            c1, c2, end = coords
            for k in range(1, C.BEZIER_STEPS + 1):
                t = k / C.BEZIER_STEPS
                mt = 1 - t
                bx = (mt ** 3 * cur[0] + 3 * mt ** 2 * t * c1[0]
                      + 3 * mt * t ** 2 * c2[0] + t ** 3 * end[0])
                by = (mt ** 3 * cur[1] + 3 * mt ** 2 * t * c1[1]
                      + 3 * mt * t ** 2 * c2[1] + t ** 3 * end[1])
                poly.append(to_cm(bx, by))
            cur = end
    return poly


def _rel_map(unpacked: Path, slide_no: int) -> dict[str, str]:
    p = Path(unpacked) / "ppt" / "slides" / "_rels" / f"slide{slide_no}.xml.rels"
    out: dict[str, str] = {}
    if not p.is_file():
        return out
    root = ET.parse(p).getroot()
    for r in root:
        out[r.get("Id")] = r.get("Target", "")
    return out


def parse_slide(unpacked: Path, slide_no: int) -> dict:
    """解析一页：形状清单（含 custGeom 折线、图片、文本）+ 动画时间轴。"""
    unpacked = Path(unpacked)
    theme = load_theme_colors(unpacked)
    rels = _rel_map(unpacked, slide_no)
    src = unpacked / "ppt" / "slides" / f"slide{slide_no}.xml"
    root = ET.parse(src).getroot()
    spTree = root.find(".//p:cSld/p:spTree", NS)

    shapes: list[dict] = []
    for el in spTree:
        tag = el.tag.split("}")[1]
        if tag not in ("sp", "pic", "grpSp", "graphicFrame"):
            continue
        nv = el.find(".//p:cNvPr", NS)
        if nv is None:
            continue
        sid, name = nv.get("id"), nv.get("name", "")
        xfrm = el.find(".//a:xfrm", NS)
        x = y = w = h = 0
        if xfrm is not None:
            off = xfrm.find("a:off", NS)
            ext = xfrm.find("a:ext", NS)
            if off is not None:
                x, y = int(off.get("x", "0")), int(off.get("y", "0"))
            if ext is not None:
                w, h = int(ext.get("cx", "0")), int(ext.get("cy", "0"))

        info = {
            "id": sid, "name": name, "kind": tag,
            "x_cm": round(x / C.EMU_PER_CM, 3), "y_cm": round(y / C.EMU_PER_CM, 3),
            "w_cm": round(w / C.EMU_PER_CM, 3), "h_cm": round(h / C.EMU_PER_CM, 3),
            "geom": None, "line_color": None, "polyline": None,
            "media": None, "text": None,
        }
        sp_pr = el.find("p:spPr", NS)
        if sp_pr is None:
            sp_pr = el.find("p:grpSpPr", NS)
        if sp_pr is not None:
            pg = sp_pr.find("a:prstGeom", NS)
            if pg is not None:
                info["geom"] = pg.get("prst")
            info["polyline"] = _flatten_custgeom(sp_pr, x, y, w, h)
            clr = sp_pr.find(".//a:ln/a:solidFill/a:srgbClr", NS)
            if clr is not None:
                info["line_color"] = "#" + clr.get("val", "000000")
            else:
                style = el.find("p:style", NS)
                if style is not None:
                    ref = style.find("a:lnRef/a:schemeClr", NS)
                    if ref is not None and theme:
                        base = theme.get(ref.get("val", ""), "4472C4")
                        mod = ref.find("a:lumMod", NS)
                        factor = int(mod.get("val", "100000")) / 100000 if mod is not None else 1.0
                        r, g, b = lum_mod(base, factor)
                        info["line_color"] = f"#{r:02X}{g:02X}{b:02X}"
        if tag == "pic":
            blip = el.find(".//a:blip", NS)
            if blip is not None:
                rid = blip.get(f"{{{NS['r']}}}embed")
                tgt = rels.get(rid, "")
                if tgt:
                    info["media"] = "ppt/" + tgt.replace("../", "")
        texts = [t.text or "" for t in el.findall(".//a:t", NS)]
        if texts:
            info["text"] = "".join(texts)
        shapes.append(info)

    timing = root.find("p:timing", NS)
    nodes: list[dict] = []
    if timing is not None:
        _walk_timing(timing, 0, nodes, "")
    return {"slide_no": slide_no, "shapes": shapes, "timing": nodes}


# ---------------------------------------------------------------- 动画
BEHAVIOR_TAGS = ("set", "anim", "animMotion", "animEffect", "animRot",
                 "animScale", "cmd", "audio", "video", "audioFile", "videoFile")


def _collect_behaviors(tn: ET.Element) -> list[dict]:
    out: list[dict] = []

    def walk(el):
        for beh in el:
            btag = beh.tag.split("}")[1]
            if btag in ("par", "seq"):
                continue
            if btag in BEHAVIOR_TAGS:
                for tgt in beh.findall(".//p:tgtEl/p:spTgt", NS):
                    out.append({"kind": "spTgt", "shape_id": tgt.get("spid")})
                ctn = beh.find(".//p:cTn", NS)
                if ctn is not None and ctn.get("dur") not in (None, "indefinite"):
                    try:
                        out.append({"kind": "dur", "ms": int(ctn.get("dur"))})
                    except ValueError:
                        pass
            elif btag not in ("extLst", "cond"):
                walk(beh)

    walk(tn)
    return out


def _walk_timing(node: ET.Element, depth: int, out: list, parent_id: str) -> None:
    for child in node:
        tag = child.tag.split("}")[1]
        if tag in ("cond", "extLst"):
            continue
        if tag == "tnLst":
            _walk_timing(child, depth, out, parent_id)
            continue
        tn = child.find("p:cTn", NS)
        if tn is None:
            continue
        nid = tn.get("id", "")
        st = tn.find("p:stCondLst/p:cond", NS) or tn.find("p:stCond", NS)
        delay = 0
        if st is not None:
            try:
                delay = int(st.get("delay") or 0)
            except ValueError:
                delay = 0
        out.append({"depth": depth, "tag": tag, "node_id": nid,
                    "node_type": tn.get("nodeType", ""), "delay_ms": delay,
                    "parent": parent_id, "behaviors": _collect_behaviors(tn)})
        sub = tn.find("p:childTnLst", NS)
        if sub is not None:
            _walk_timing(sub, depth + 1, out, nid)


def animation_order(slide: dict) -> list[dict]:
    """按动画触发顺序列出被动画的形状。

    每个形状只取第一次出现（作者通常让每条旋律线只画一次）。
    """
    name_by_id = {s["id"]: s["name"] for s in slide["shapes"]}
    # 沿父链累加 delay
    by_id = {n["node_id"]: n for n in slide["timing"]}

    def total_delay(node_id: str) -> int:
        n = by_id.get(node_id)
        if n is None:
            return 0
        d = n["delay_ms"] or 0
        return d + total_delay(n["parent"]) if n["parent"] else d

    seen: set[str] = set()
    out: list[dict] = []
    for n in slide["timing"]:
        if n["depth"] != 4:
            continue
        for b in n["behaviors"]:
            if b["kind"] != "spTgt":
                continue
            sid = b["shape_id"]
            if sid in seen:
                continue
            seen.add(sid)
            out.append({"shape_id": sid, "name": name_by_id.get(sid, sid),
                        "delay_ms": total_delay(n["node_id"])})
    out.sort(key=lambda d: d["delay_ms"])
    return out


# ---------------------------------------------------------------- 自动挑页
def melody_slide_candidates(unpacked: Path) -> list[dict]:
    """给每页打分，找出"乐谱页"候选。

    特征：自由曲线（custGeom）多 + 大幅图片多 + 文字少。
    """
    out = []
    for n in slide_numbers(unpacked):
        try:
            sl = parse_slide(unpacked, n)
        except Exception:
            continue
        curves = [s for s in sl["shapes"] if s["polyline"] and len(s["polyline"]) >= 8]
        pics = [s for s in sl["shapes"] if s["kind"] == "pic"]
        big_pics = [p for p in pics if p["w_cm"] * p["h_cm"] > 200]
        text_len = sum(len(s["text"] or "") for s in sl["shapes"])
        score = len(curves) * 3.0 + len(big_pics) * 1.5 - text_len / 60.0
        out.append({"slide_no": n, "score": round(score, 2),
                    "curves": len(curves), "pics": len(pics),
                    "big_pics": len(big_pics), "text_len": text_len})
    out.sort(key=lambda d: -d["score"])
    return out


def score_image_candidates(slide: dict, unpacked: Path) -> list[dict]:
    """乐谱页上所有"图片"候选，按面积从大到小。

    光按面积挑会选到整页背景图（它比谱面大图还大），
    所以这里只排序，真正的判断交给调用方 —— 把每张图都试读一遍，
    看哪张真能读出简谱。
    """
    pics = [s for s in slide["shapes"] if s["kind"] == "pic" and s["media"]]
    out = []
    for pic in pics:
        src = Path(unpacked) / pic["media"]
        if not src.is_file():
            continue
        out.append({"shape": pic, "path": src,
                    "w_cm": pic["w_cm"], "h_cm": pic["h_cm"],
                    "x_cm": pic["x_cm"], "y_cm": pic["y_cm"],
                    "area": pic["w_cm"] * pic["h_cm"]})
    out.sort(key=lambda d: -d["area"])
    return out


def score_image_of(slide: dict, unpacked: Path) -> dict | None:
    """乐谱页上那块"整页谱面大图"——面积最大的图片（不做内容校验）。"""
    cands = score_image_candidates(slide, unpacked)
    return cands[0] if cands else None


def curves_of(slide: dict) -> list[dict]:
    """页面上的自由曲线（旋律线候选）。"""
    return [s for s in slide["shapes"] if s["polyline"] and len(s["polyline"]) >= 8]
