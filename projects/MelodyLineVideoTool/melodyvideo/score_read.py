# -*- coding: utf-8 -*-
"""自动读谱：从简谱图片提取「级数 / 时值 / 倚音 / 升号 / 歌词字位」。

流程
----
1. 二值化 → 连通域 → 按外形筛出"数字形"候选
2. 按 cy 聚类 → 谱行（音符数太少的带是歌词行，剔除）
3. 细笔画 + 抬高的候选 = 升号（♯），从音符里剔除并记录它修饰的音
4. OCR 空结果 + 窄而高 = 圆括号（记录下来用于判断倚音组）
5. 字形聚类 + 簇内多数投票 → 每个候选的级数（1-7）；识别成 0 的算休止符，不算音符
6. 时值：下划线条数 → 拍数；附点 ×1.5；行内减时线（延长线）顺延其后所有音
7. 倚音：被圆括号括起来的一组音符 → 0.25 拍（覆盖下划线规则）
8. 歌词：列投影切分出逐字框（高亮只需要字框，不依赖 OCR 文字）

不负责：调号、八度。
调号与八度由 align.py 从**音频**反推（演唱基频直接给出绝对音高），
比从图片认升号/八度点更可靠；本模块只把升号信息带出去供人工核对。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from . import config as C


# ---------------------------------------------------------------- 连通域
def components(binary: np.ndarray) -> list[dict]:
    """8 邻接连通域。"""
    lab, _ = ndimage.label(binary, structure=np.ones((3, 3), dtype=int))
    objs = ndimage.find_objects(lab)
    out = []
    for i, sl in enumerate(objs, start=1):
        if sl is None:
            continue
        ys, xs = sl
        h, w = ys.stop - ys.start, xs.stop - xs.start
        area = int((lab[sl] == i).sum())
        if area < 3:
            continue
        mask = (lab[sl] == i)
        stroke = float(ndimage.distance_transform_edt(mask).max()) * 2
        # 行内墨迹的 x 重心：上三分之一 vs 中三分之一。
        # 圆括号中段会鼓起，"(" 中段偏左、")" 中段偏右，据此区分左右括号。
        rows_idx = np.nonzero(mask.any(axis=1))[0]
        cx_top = cx_mid = float("nan")
        if len(rows_idx):
            thirds = (0, len(rows_idx) // 3, 2 * len(rows_idx) // 3, len(rows_idx))
            prof = []
            for r in rows_idx:
                cols = np.nonzero(mask[r])[0]
                prof.append(float(cols.mean()))
            prof = np.asarray(prof)
            if thirds[1] > thirds[0]:
                cx_top = float(prof[thirds[0]:thirds[1]].mean())
            if thirds[2] > thirds[1]:
                cx_mid = float(prof[thirds[1]:thirds[2]].mean())
        out.append({
            "x": int(xs.start), "y": int(ys.start), "w": int(w), "h": int(h),
            "area": area, "cx": float(xs.start + w / 2),
            "cy": float(ys.start + h / 2),
            "right": int(xs.stop), "bottom": int(ys.stop),
            "density": area / float(max(1, w * h)),
            "stroke": stroke,
            "cx_top": cx_top, "cx_mid": cx_mid,
        })
    return out


# ---------------------------------------------------------------- 尺度标定
def dominant_height(comps: list[dict]) -> float:
    """标定谱面的"字符尺度"：哪个字高上聚集的连通域最多。

    简谱数字是谱面里数量最多、字高最齐的一类字形，
    用这个高度当基准，后面所有阈值都按比例走 —— 换分辨率的谱面也能用。
    """
    hs = np.array([c["h"] for c in comps if c["area"] >= 20 and c["h"] >= 8])
    if len(hs) == 0:
        return 40.0
    best, best_cnt = 40.0, -1
    for cand in range(10, 130):
        cnt = int(np.sum(np.abs(hs - cand) <= 0.10 * cand))
        if cnt > best_cnt:
            best, best_cnt = float(cand), cnt
    return best


class Scale:
    """按谱面字符尺度换算的阈值集合。"""

    def __init__(self, h: float):
        self.h = float(h)
        self.digit_h = (0.80 * h, 1.25 * h)
        self.digit_w = (0.30 * h, 0.85 * h)
        self.row_gap = 1.00 * h
        self.row_tol = 0.08 * h          # 谱行内字高一致的容差
        self.paren_w = 0.45 * h          # 括号比数字窄
        self.paren_h = 1.05 * h          # 括号比数字高
        self.flat_h = 0.25 * h           # 下划线/延长线厚度上限
        self.flat_w = 0.26 * h           # 下划线最短长度
        self.dash_w = 1.15 * h           # 减时线最长长度
        self.dot_lo, self.dot_hi = 0.15 * h, 0.34 * h
        self.underline_sep = 0.13 * h    # 两条下划线的间距
        self.below = 0.60 * h            # 下划线在数字下方多远
        self.above = 0.25 * h


# ---------------------------------------------------------------- 谱行
def detect_rows(bands: list[list[dict]], sc: Scale) -> list[dict]:
    """把按 cy 聚类得到的候选带筛成谱行。

    歌词行也会混进候选（汉字的字高与数字接近），但两者有两个稳定差别：
      * 谱行是一长排，歌词行只有零星几个 → 用"数量下限"剔除
      * 谱行的数字基线一致（字高几乎相同），歌词字高低错落 → 用"字高一致性"剔除
    """
    if not bands:
        return []
    counts = [len(b) for b in bands]
    min_count = max(4, int(0.35 * max(counts)))
    rows = []
    for g in bands:
        if len(g) < min_count:
            continue
        hs = np.array([d["h"] for d in g])
        med_h = float(np.median(hs))
        if float(np.mean(np.abs(hs - med_h) <= sc.row_tol)) < C.ROW_HEIGHT_UNIFORM:
            continue
        notes = sorted(g, key=lambda d: d["x"])
        rows.append({
            "row": len(rows) + 1,
            "y0": min(d["y"] for d in notes),
            "y1": max(d["bottom"] for d in notes),
            "notes": notes,
        })
    return rows


def _group_by_cy(cands: list[dict], sc: Scale) -> list[list[dict]]:
    order = sorted(cands, key=lambda d: d["cy"])
    groups: list[list[dict]] = []
    for c in order:
        if groups and c["cy"] - groups[-1][-1]["cy"] <= sc.row_gap:
            groups[-1].append(c)
        else:
            groups.append([c])
    return groups


# ---------------------------------------------------------------- OCR
def _crop_gray(gray: np.ndarray, c: dict, pad: int = 4) -> np.ndarray:
    x0 = max(0, c["x"] - pad)
    y0 = max(0, c["y"] - pad)
    x1 = min(gray.shape[1], c["x"] + c["w"] + pad)
    y1 = min(gray.shape[0], c["y"] + c["h"] + pad)
    return gray[y0:y1, x0:x1]


def _ocr_image(gray: np.ndarray, c: dict):
    im = Image.fromarray(_crop_gray(gray, c)).convert("L")
    im = im.resize((im.width * 4, im.height * 4), Image.LANCZOS)
    a = 255 - np.asarray(im)
    a = np.pad(a, 20, constant_values=255)
    return Image.fromarray(a.astype(np.uint8))


def ocr_digit(gray: np.ndarray, c: dict) -> str:
    """单字符 OCR，白名单 0-7；识别不出返回空串。"""
    import pytesseract
    from .utils import resolve_tool
    pytesseract.pytesseract.tesseract_cmd = resolve_tool("tesseract")
    cfg = f"--psm 10 -c tessedit_char_whitelist={C.OCR_WHITELIST}"
    txt = pytesseract.image_to_string(_ocr_image(gray, c), config=cfg).strip()
    return txt[:1] if txt else ""


def _shape_features(gray: np.ndarray, comps: list[dict]) -> np.ndarray:
    feats = []
    for c in comps:
        im = _crop_gray(gray, c, pad=2)
        arr = np.asarray(Image.fromarray(im).resize((32, 32), Image.LANCZOS),
                         dtype=np.float64)
        arr = (arr - arr.mean()) / (arr.std() + 1e-6)
        feats.append(arr.ravel())
    return np.stack(feats) if feats else np.zeros((0, 1024))


def label_digits(gray: np.ndarray, comps: list[dict],
                 raw: list[str] | None = None) -> list[str]:
    """给候选定级数：字形聚类 + 簇内多数投票。

    单字符 OCR 偶尔会错（"3" 看成 "8"、"6" 看成 "3"），同一字形的簇能纠正它。
    聚类数由"不同级数的个数 +（还有认不出的一类时）1"决定：单字符 OCR 已经够准，
    它给出的不同标签数就是字形种类数的可靠估计（比轮廓系数稳）。

    另外做一次纯度检查：若某个簇里出现两种不同的有效标签，说明两类字形被合并了，
    聚类数 +1 重试。
    """
    if not comps:
        return []
    if raw is None:
        raw = [ocr_digit(gray, c) for c in comps]

    from sklearn.cluster import KMeans

    X = _shape_features(gray, comps)
    valid = sorted({r for r in raw if r})
    base_k = len(valid) + (1 if any(r == "" for r in raw) else 0)
    km = None
    for k in range(max(2, base_k), min(base_k + 3, len(comps) - 1) + 1):
        cand = KMeans(n_clusters=k, n_init=10, random_state=0).fit(X)
        if km is None:
            km = cand
        pure = True
        for kk in set(cand.labels_):
            labs = {raw[i] for i in range(len(comps))
                    if cand.labels_[i] == kk and raw[i]}
            if len(labs) > 1:
                pure = False
        if pure:
            km = cand
            break
    labels = list(raw)
    for kk in sorted(set(km.labels_)):
        idx = [i for i in range(len(comps)) if km.labels_[i] == kk]
        votes = [raw[i] for i in idx if raw[i]]
        if not votes:
            continue                       # 整簇都认不出 → 保持空
        lab = max(set(votes), key=votes.count)
        for i in idx:
            labels[i] = lab
    return labels


# ---------------------------------------------------------------- 升号 / 括号
def split_sharps(cands: list[dict]) -> tuple[list[dict], list[dict]]:
    """把升号（♯）从音符候选里分出来。

    升号的特征：笔画细（最大内切圆小）+ 整体抬高（写在数字的左上方）。
    两个条件同时成立才算升号，避免误伤本来就稀疏的数字。
    """
    if not cands:
        return [], []
    med_stroke = float(np.median([c["stroke"] for c in cands]))
    med_top = float(np.median([c["y"] for c in cands]))
    med_h = float(np.median([c["h"] for c in cands]))
    sharps, rest = [], []
    for c in cands:
        thin = c["stroke"] < 0.6 * med_stroke
        raised = c["y"] < med_top - 0.06 * med_h
        (sharps if (thin and raised) else rest).append(c)
    return sharps, rest


def find_parens(cands: list[dict], raw: list[str], sc: Scale) -> list[dict]:
    """圆括号：OCR 认不出（空）+ 窄 + 比本行数字高。

    圆括号的笔画细、比数字略高、且明显更窄（数字最窄的"1"也有 17px 宽，
    括号只有 14~16px）。返回的每一项带 side = "L"/"R"：
    圆括号中段会鼓起，"(" 中段偏左、")" 中段偏右。
    """
    if not cands:
        return []
    med_h = float(np.median([c["h"] for c in cands]))
    out = []
    for i, c in enumerate(cands):
        # 括号比本行数字高（用行内中位字高做基准），且明显更窄
        if raw[i] != "" or c["w"] > sc.paren_w or c["h"] < med_h * 1.04:
            continue
        side = "R" if (c["cx_mid"] == c["cx_mid"] and c["cx_top"] == c["cx_top"]
                       and c["cx_mid"] > c["cx_top"]) else "L"
        c = dict(c)
        c["side"] = side
        out.append(c)
    return out


# ---------------------------------------------------------------- 时值
def read_rhythm(comps: list[dict], notes: list[dict], sc: Scale) -> dict:
    """时值：下划线档位 / 附点 / 减时线（延长线）。

    下划线 = 扁平宽组件，位于数字底边下方 22px 内；1 条 = 八分(0.5 拍)，
    2 条 = 十六分(0.25 拍)。
    减时线 = 扁平组件且落在数字高度带内 → 延续前一音的时值（记在 dash_after）。
    """
    tops = np.array([n["y"] for n in notes])
    bots = np.array([n["bottom"] for n in notes])
    top_m, bot_m = float(np.median(tops)), float(np.median(bots))
    flats = [c for c in comps if c["h"] <= sc.flat_h and c["w"] >= sc.flat_w]
    unders = [c for c in flats
              if bot_m - 0.10 * sc.h <= c["cy"] <= bot_m + sc.below
              and c["w"] >= 0.33 * sc.h]
    dashes = [c for c in flats
              if top_m - 0.10 * sc.h <= c["cy"] <= bot_m + 0.10 * sc.h
              and c["w"] <= sc.dash_w]
    dots = [c for c in comps
            if sc.dot_lo <= c["w"] <= sc.dot_hi and sc.dot_lo <= c["h"] <= sc.dot_hi]

    items = []
    for ci, n in enumerate(notes):
        levels = set()
        for u in unders:
            ov = min(n["right"], u["right"]) - max(n["x"], u["x"])
            if ov > 0.3 * min(n["w"], u["w"]):
                levels.add(round(u["cy"] / sc.underline_sep))
        ul = len(levels)
        base = {0: 1.0, 1: 0.5, 2: 0.25}.get(ul, 1.0)
        if ul > 2:
            base = 0.125
        dotted = any(8 <= (d["cx"] - n["cx"]) <= 36
                     and abs(d["cy"] - n["cy"]) <= 0.45 * n["h"] for d in dots)
        items.append({"comp": ci, "beats": base * (1.5 if dotted else 1.0),
                      "underline": ul, "dotted": dotted})

    dash_items = []
    for d in dashes:
        before = [it for it in items if notes[it["comp"]]["cx"] < d["cx"]]
        if not before:
            continue
        tgt = before[-1]
        dash_items.append({"after_comp": tgt["comp"], "x": d["x"], "w": d["w"],
                           "beats": items[tgt["comp"]]["beats"]
                           / (1.5 if items[tgt["comp"]]["dotted"] else 1.0)})
    return {"items": items, "dashes": dash_items}


# ---------------------------------------------------------------- 倚音
def grace_from_parens(parens: list[dict], notes: list[dict]) -> set[int]:
    """被圆括号括住的音符组 = 倚音。

    每个右括号找它左边最近的左括号，两者之间的音符即为倚音组。
    """
    lefts = sorted([p for p in parens if p["side"] == "L"], key=lambda d: d["x"])
    rights = sorted([p for p in parens if p["side"] == "R"], key=lambda d: d["x"])
    grace: set[int] = set()
    for r in rights:
        cand = [l for l in lefts if l["x"] < r["x"]]
        if not cand:
            continue
        left = cand[-1]
        for ci, n in enumerate(notes):
            if left["x"] < n["x"] and n["right"] <= r["x"]:
                grace.add(ci)
    return grace


# ---------------------------------------------------------------- 歌词
def split_lyric_row(gray: np.ndarray, y0: int, y1: int, sc: Scale) -> list[dict]:
    """列投影切分歌词带，得到逐字框。

    不用连通域：CJK 连通域高矮不一，固定阈值筛不准。列投影按 0 谷切分更稳。
    """
    band = gray[max(0, y0):min(gray.shape[0], y1)]
    if band.size == 0:
        return []
    binary = band < C.INK_THRESHOLD
    col = binary.sum(axis=0)
    nz = np.nonzero(col)[0]
    if len(nz) == 0:
        return []
    gap = max(3, int(0.10 * sc.h))
    groups: list[list[int]] = [[nz[0]]]
    for x in nz[1:]:
        if x - groups[-1][-1] > gap:
            groups.append([x])
        else:
            groups[-1].append(x)
    out = []
    for g in groups:
        x0, x1 = g[0], g[-1]
        sub = binary[:, x0:x1 + 1]
        rows = np.nonzero(sub.sum(axis=1))[0]
        if len(rows) == 0:
            continue
        yy0 = max(0, y0) + int(rows[0])
        yy1 = max(0, y0) + int(rows[-1])
        h = yy1 - yy0 + 1
        if h < 0.40 * sc.h:
            continue
        out.append({"x0": int(x0), "x1": int(x1),
                    "y0": int(yy0), "y1": int(yy1), "h": int(h),
                    "cx": float((x0 + x1) / 2), "cy": float((yy0 + yy1) / 2)})
    return out


def read_lyrics(gray: np.ndarray, rows: list[dict], height: int,
                sc: Scale) -> dict[str, list[dict]]:
    """每行谱下方的歌词带 = 本行数字底部到下一行数字顶部之间。

    这段区间里除了歌词行还可能有别的东西（装饰、残留笔画），所以先在区间内
    找"墨迹最密的一条横行"，把它当歌词行，再做列投影切分。
    """
    result: dict[str, list[dict]] = {}
    for i, r in enumerate(rows):
        lo = r["y1"] + 2
        hi = rows[i + 1]["y0"] - 2 if i + 1 < len(rows) else height - 2
        band = gray[max(0, lo):min(gray.shape[0], hi)]
        if band.size == 0:
            continue
        ink = (band < C.INK_THRESHOLD).sum(axis=1)
        y0, y1 = _densest_row_band(ink, max(0, lo))
        chars = split_lyric_row(gray, y0, y1, sc)
        if not chars:
            continue
        maxh = max(c["h"] for c in chars)
        for c in chars:
            c["is_punct"] = c["h"] < C.PUNCT_HEIGHT_RATIO * maxh
        result[str(r["row"])] = chars
    return result


def _densest_row_band(ink: np.ndarray, offset: int) -> tuple[int, int]:
    """在区间里找墨迹最密的一条横行，返回 (y0, y1)。"""
    if ink.size == 0:
        return offset, offset
    thr = max(1, int(0.05 * ink.max()))
    rows = np.nonzero(ink >= thr)[0]
    if len(rows) == 0:
        return offset, offset + int(ink.size)
    groups: list[list[int]] = [[rows[0]]]
    for r in rows[1:]:
        if r - groups[-1][-1] <= 2:
            groups[-1].append(r)
        else:
            groups.append([r])
    best = max(groups, key=lambda g: (len(g), sum(ink[g[0]:g[-1] + 1])))
    return offset + int(best[0]), offset + int(best[-1]) + 1


# ---------------------------------------------------------------- 入口
def read_score(score_path: Path | str) -> dict:
    """读一整页简谱图，返回 rows / lyric_chars。"""
    gray = np.asarray(Image.open(score_path).convert("L"))
    comps = components(gray < C.INK_THRESHOLD)
    sc = Scale(dominant_height(comps))
    cands = [c for c in comps
             if sc.digit_h[0] <= c["h"] <= sc.digit_h[1]
             and sc.digit_w[0] <= c["w"] <= sc.digit_w[1]]
    rows = detect_rows(_group_by_cy(cands, sc), sc)
    if not rows:
        raise RuntimeError(f"{score_path} 里没找到简谱数字，检查是否为谱面原图")

    for r in rows:
        sharps, cands2 = split_sharps(r["notes"])
        raw = [ocr_digit(gray, c) for c in cands2]
        parens = find_parens(cands2, raw, sc)
        # 括号不是音符，先摘出去，别让后面的聚类把它们当成数字
        par_x = {(p["x"], p["y"]) for p in parens}
        digits = [c for c in cands2 if (c["x"], c["y"]) not in par_x]
        raw_d = [raw[i] for i, c in enumerate(cands2) if (c["x"], c["y"]) not in par_x]
        labels = label_digits(gray, digits, raw_d)

        keep = []
        for c, lab in zip(digits, labels):
            if lab not in ("1", "2", "3", "4", "5", "6", "7"):
                continue
            c["degree"] = int(lab)
            keep.append(c)
        for ci, c in enumerate(keep):
            c["comp"] = ci
        r["notes"] = keep
        r["y0"] = min(c["y"] for c in keep)
        r["y1"] = max(c["bottom"] for c in keep)

        # 升号：它左边的第一个音符 +1
        acc = {}
        for sh in sorted(sharps, key=lambda d: d["x"]):
            for ci, c in enumerate(keep):
                if 0 <= c["x"] - sh["right"] <= 30:
                    acc[ci] = 1
                    break

        rhythm = read_rhythm(comps, keep, sc)
        grace = grace_from_parens(parens, keep)
        items = {it["comp"]: it for it in rhythm["items"]}
        for c in keep:
            it = items[c["comp"]]
            c["beats"] = it["beats"]
            c["underline"] = it["underline"]
            c["dotted"] = it["dotted"]
            c["grace"] = c["comp"] in grace
            c["acc"] = acc.get(c["comp"], 0)
            if c["grace"]:
                c["beats"] = C.GRACE_BEATS
        dash_after = {d["after_comp"]: d["beats"] for d in rhythm["dashes"]}
        for c in keep:
            c["dash_after"] = dash_after.get(c["comp"], 0.0)

    lyric_chars = read_lyrics(gray, rows, gray.shape[0], sc)
    return {"image": {"w": int(gray.shape[1]), "h": int(gray.shape[0]),
                      "scale_h": sc.h},
            "rows": rows, "lyric_chars": lyric_chars}
