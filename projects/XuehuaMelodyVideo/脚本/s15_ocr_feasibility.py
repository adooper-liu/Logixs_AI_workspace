# -*- coding: utf-8 -*-
"""s15：OCR 读谱可行性验证。

拿人工读谱表（score_notes.py）当真值，测三种识别路径的准确率：
  A) tesseract 单字符（白名单 0-7）
  B) 自监督模板匹配（按字形聚类，每类取原型，再人工标一次）
  C) 歌词汉字 OCR（paddleocr / tesseract chi_sim）

用法：python s15_ocr_feasibility.py
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc  # noqa: E402
import score_notes as sn  # noqa: E402

TS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def crop_digit(gray: np.ndarray, c: dict, pad: int = 4) -> Image.Image:
    x0 = max(0, c["x"] - pad)
    y0 = max(0, c["y"] - pad)
    x1 = min(gray.shape[1], c["x"] + c["w"] + pad)
    y1 = min(gray.shape[0], c["y"] + c["h"] + pad)
    im = Image.fromarray(gray[y0:y1, x0:x1]).convert("L")
    im = im.resize((im.width * 4, im.height * 4), Image.LANCZOS)
    # 反白 + 加白边（tesseract 对浅底深字更稳，这里转成黑底白字）
    a = 255 - np.asarray(im)
    a = np.pad(a, 20, constant_values=255)
    return Image.fromarray(a.astype(np.uint8))


def ocr_tess(im: Image.Image) -> str:
    import pytesseract
    cfg = "--psm 10 -c tessedit_char_whitelist=01234567"
    txt = pytesseract.image_to_string(im, config=cfg).strip()
    return txt[:1] if txt else ""


def main() -> int:
    gray = np.asarray(Image.open(mc.SCORE_DIR / "score_raw.png").convert("L"))
    comps = mc.read_json(mc.WORK_DIR / "score_components.json")

    # --- 真值：组件序号 → 级数 ---
    truth: dict[tuple[int, int], int] = {}
    for row, lst in sn.ROW_NOTES.items():
        for ci, deg, _oct, _acc in lst:
            truth[(row, ci)] = deg

    print("[s15] A) tesseract 单字符识别：")
    ok = tot = 0
    conf = Counter()
    for r in comps:
        row = r["row"]
        for ci, c in enumerate(r["notes"]):
            if (row, ci) not in truth:
                continue          # ♯ / 休止符 / 括号 等非音符组件
            gt = truth[(row, ci)]
            im = crop_digit(gray, c)
            pred = ocr_tess(im)
            tot += 1
            if pred == str(gt):
                ok += 1
            else:
                conf[(gt, pred)] += 1
            if gt != 1:          # "1"（竖线）最容易被误判，单独看一下
                pass
    print(f"    音符总数 {tot}，tesseract 正确 {ok}，准确率 {ok / tot:.1%}")
    if conf:
        print(f"    错分明细（真值→预测）：{dict(conf)}")

    # --- B) 自监督模板匹配：按 32x32 归一化后的字形做聚类 ---
    print("\n[s15] B) 自监督模板匹配（k-means 聚类 + 每簇多数投票）：")
    from sklearn.cluster import KMeans
    feats = []
    keys = []
    for r in comps:
        row = r["row"]
        for ci, c in enumerate(r["notes"]):
            if (row, ci) not in truth:
                continue
            im = crop_digit(gray, c, pad=2)
            a = np.asarray(im.resize((32, 32), Image.LANCZOS), dtype=float)
            a = (a - a.mean()) / (a.std() + 1e-6)
            feats.append(a.ravel())
            keys.append((row, ci))
    X = np.stack(feats)
    km = KMeans(n_clusters=8, n_init=10, random_state=0).fit(X)
    # 每簇用真值多数投票当标签（模拟"人工标一次"的成本）
    lab = {}
    for k in range(8):
        idx = np.nonzero(km.labels_ == k)[0]
        votes = Counter(truth[keys[i]] for i in idx)
        lab[k] = votes.most_common(1)[0][0]
        print(f"    簇{k}: n={len(idx):2d} 真值分布={dict(votes)} → 标签 {lab[k]}")
    pred = [lab[k] for k in km.labels_]
    gt = [truth[key] for key in keys]
    okb = sum(1 for p, g in zip(pred, gt) if p == g)
    print(f"    模板匹配正确 {okb}/{len(gt)}，准确率 {okb / len(gt):.1%}")

    # --- C) 歌词汉字 ---
    print("\n[s15] C) 歌词汉字识别：")
    from lyric_map import LYRIC_BANDS, split_row
    try:
        from paddleocr import PaddleOCR
        ocr = PaddleOCR(lang="ch", use_textline_orientation=False)
        use_paddle = True
    except Exception as e:
        print(f"    paddleocr 不可用（{type(e).__name__}: {e}），改用 tesseract chi_sim")
        ocr = None
        use_paddle = False

    def paddle_texts(img: np.ndarray) -> list[str]:
        """兼容 paddleocr 2.x(ocr) 与 3.x(predict) 两套 API。"""
        res = ocr.predict(img) if hasattr(ocr, "predict") else ocr.ocr(img, cls=False)
        out: list[str] = []
        r = res[0] if isinstance(res, (list, tuple)) else res
        if isinstance(r, dict):
            if "rec_texts" in r:
                out = list(r["rec_texts"])
            elif "text" in r:
                out = [r["text"]]
        elif isinstance(r, (list, tuple)):
            for item in r:
                if isinstance(item, (list, tuple)) and item and isinstance(item[0], (list, tuple)):
                    out.append(item[0][0])
                elif isinstance(item, str):
                    out.append(item)
        return [t for t in out if t]

    for row, (y0, y1) in LYRIC_BANDS.items():
        band = Image.fromarray(gray[y0:y1]).convert("L")
        band = band.resize((band.width * 2, band.height * 2), Image.LANCZOS)
        chars = split_row(gray, y0, y1)
        if chars:
            maxh = max(c["h"] for c in chars)
            for c in chars:
                c["is_punct"] = c["h"] < 0.55 * maxh
        real = [c for c in chars if not c["is_punct"]]
        if use_paddle:
            texts = paddle_texts(np.asarray(band))
        else:
            import pytesseract
            texts = pytesseract.image_to_string(
                band, lang="chi_sim", config="--psm 7").split()
        expect = sn.ROW_LYRICS[row]
        print(f"    行{row}: 期望 {len(expect)} 字 / 检出字位 {len(real)} / OCR 文本 {len(texts)}")
        print(f"      期望: {expect}")
        print(f"      OCR : {''.join(texts)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
