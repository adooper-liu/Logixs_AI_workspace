// 标识规范页 v2：修正安全区取界、版式节奏、色值与页脚
#target illustrator

(function () {
    var OUT = new Folder("D:/Logix _aii/brand");
    var W = 1080, H = 1620, M = 90;

    var INK = rgb(18, 20, 26), WHITE = rgb(255, 255, 255), ACCENT = rgb(255, 106, 26);
    var PAPER = rgb(244, 244, 241), DARK = rgb(16, 19, 25);
    var MUTED = rgb(122, 127, 136), HAIR = rgb(210, 208, 200), NOTE = rgb(150, 148, 140);

    function rgb(r, g, b) { var c = new RGBColor(); c.red = r; c.green = g; c.blue = b; return c; }

    function font(candidates) {
        var list = candidates.split(",");
        for (var i = 0; i < list.length; i++) {
            try { return app.textFonts.getByName(list[i].replace(/^\s+|\s+$/g, "")); } catch (e) { }
        }
        throw new Error("no font in: " + candidates);
    }

    function txt(doc, str, fontList, size, tracking, color, left, baseline) {
        var tf = doc.textFrames.add();
        tf.contents = str;
        var ca = tf.textRange.characterAttributes;
        ca.textFont = font(fontList);
        ca.size = size;
        ca.tracking = tracking;
        ca.fillColor = color;
        var a = tf.anchor;
        var p = tf.position;
        tf.position = [p[0] + (left - a[0]), p[1] + (baseline - a[1])];
        return tf;
    }

    function box(doc, top, left, w, h, fill, stroke) {
        var r = doc.pathItems.rectangle(top, left, w, h);
        if (fill) { r.filled = true; r.fillColor = fill; } else { r.filled = false; }
        if (stroke) { r.stroked = true; r.strokeColor = stroke; r.strokeWidth = 1; } else { r.stroked = false; }
        return r;
    }

    function dashed(doc, top, left, w, h) {
        var r = box(doc, top, left, w, h, null, rgb(178, 176, 168));
        r.dashed = true;
        r.strokeDashes = [5, 5];
        return r;
    }

    for (var i = app.documents.length - 1; i >= 0; i--) {
        app.documents[i].close(SaveOptions.DONOTSAVECHANGES);
    }

    var doc = app.documents.add(DocumentColorSpace.RGB, W, H);
    doc.artboards[0].artboardRect = [0, 0, W, -H];
    box(doc, 0, 0, W, H, WHITE);

    // 方向 C 标志，返回两个文字框；withSup=false 时不出上标
    function mark(cx, baseline, s, ink, accent, withSup) {
        var t1 = txt(doc, "logixs", "SourceSansRoman-Light", 200 * s, -20, ink, 0, baseline);
        if (!withSup) {
            t1.position = [cx - t1.width / 2, t1.position[1]];
            return [t1];
        }
        var w1 = t1.width;
        var t2 = txt(doc, "PMS", "SourceCodeRoman-Medium", 52 * s, 320, accent, 0, baseline + 86 * s);
        var w2 = t2.width;
        var gap = 22 * s;
        var x0 = cx - (w1 + gap + w2) / 2;
        t1.position = [x0, t1.position[1]];
        t2.position = [x0 + w1 + gap, t2.position[1]];
        return [t1, t2];
    }

    // 用“转曲副本”量真实墨迹边界，避免字体行框把安全区撑大
    function inkBounds(frames) {
        var l = 1e9, t = -1e9, r = -1e9, b = 1e9;
        for (var i = 0; i < frames.length; i++) {
            var dup = frames[i].duplicate();
            var outlined = dup.createOutline();
            var vb = outlined.visibleBounds;
            l = Math.min(l, vb[0]); t = Math.max(t, vb[1]);
            r = Math.max(r, vb[2]); b = Math.min(b, vb[3]);
            outlined.remove();
        }
        return [l, t, r, b];
    }

    function icon(left, top, size) {
        var s = size / 1024;
        box(doc, top, left, size, size, DARK);
        var dotR = 78 * s, stemW = 156 * s, stemH = 440 * s, gap = 62 * s;
        var totalH = dotR * 2 + gap + stemH;
        var topY = top - (size - totalH) / 2;
        var cx = left + size / 2;
        var dot = doc.pathItems.ellipse(topY, cx - dotR, dotR * 2, dotR * 2);
        dot.filled = true; dot.stroked = false; dot.fillColor = ACCENT;
        var stem = doc.pathItems.roundedRectangle(topY - dotR * 2 - gap, cx - stemW / 2, stemW, stemH, stemW / 2, stemW / 2);
        stem.filled = true; stem.stroked = false; stem.fillColor = WHITE;
    }

    // ---------- 页眉 ----------
    txt(doc, "Logixs PMS", "SourceSansRoman-Semibold", 46, 0, INK, M, -128);
    txt(doc, "标识使用规范 · v1.0", "NotoSansSC-Regular", 19, 260, MUTED, M, -170);
    txt(doc, "1080 × 1620 px", "SourceCodeRoman-Light", 16, 100, MUTED, W - M - 150, -128);
    box(doc, -204, M, W - M * 2, 1, HAIR);

    // ---------- 01 主标志 ----------
    txt(doc, "01   主标志", "NotoSansSC-Regular", 17, 300, MUTED, M, -250);

    var sMain = 1.05;
    var frames = mark(W / 2, -505, sMain, INK, ACCENT, true);
    var gb = inkBounds(frames);
    var capH = 200 * sMain * 0.70;
    var pad = capH * 0.5;
    dashed(doc, gb[1] + pad, gb[0] - pad, (gb[2] - gb[0]) + pad * 2, (gb[1] - gb[3]) + pad * 2);
    txt(doc, "虚线 = 安全区，等于 0.5 × 字高（x）；四周不得进入任何文字或图形",
        "NotoSansSC-Light", 15, 80, NOTE, M, -666);

    // ---------- 02 应用 ----------
    txt(doc, "02   应用", "NotoSansSC-Regular", 17, 300, MUTED, M, -712);

    var panelW = 280, panelH = 190, gapX = 30;
    var y0 = -748;
    var xs = [M, M + panelW + gapX, M + (panelW + gapX) * 2];
    var capY = y0 - panelH - 28;

    box(doc, y0, xs[0], panelW, panelH, DARK);
    mark(xs[0] + panelW / 2, y0 - panelH / 2 - 18, 0.28, WHITE, ACCENT, true);
    txt(doc, "深底反白", "NotoSansSC-Light", 15, 200, MUTED, xs[0], capY);

    box(doc, y0, xs[1], panelW, panelH, PAPER, HAIR);
    mark(xs[1] + panelW / 2, y0 - panelH / 2 - 18, 0.28, rgb(0, 0, 0), rgb(0, 0, 0), true);
    txt(doc, "单色（黑）", "NotoSansSC-Light", 15, 200, MUTED, xs[1], capY);

    box(doc, y0, xs[2], panelW, panelH, PAPER, HAIR);
    icon(xs[2] + (panelW - 140) / 2, y0 - (panelH - 140) / 2, 140);
    txt(doc, "App 图标（i 的字点）", "NotoSansSC-Light", 15, 200, MUTED, xs[2], capY);

    // ---------- 03 最小尺寸 ----------
    txt(doc, "03   最小尺寸", "NotoSansSC-Regular", 17, 300, MUTED, M, -1032);
    txt(doc, "手机端不低于 24px；小于 18px 时去掉上标，只用 logixs",
        "NotoSansSC-Light", 15, 80, NOTE, M, -1064);

    mark(250, -1140, 32 / 200, INK, ACCENT, true);
    txt(doc, "32 px · 完整组合", "NotoSansSC-Light", 14, 120, MUTED, 176, -1184);

    mark(560, -1140, 24 / 200, INK, ACCENT, true);
    txt(doc, "24 px · 完整组合", "NotoSansSC-Light", 14, 120, MUTED, 486, -1184);

    mark(850, -1140, 18 / 200, INK, ACCENT, false);
    txt(doc, "18 px · 去上标", "NotoSansSC-Light", 14, 120, MUTED, 780, -1184);
    box(doc, -1222, M, W - M * 2, 1, HAIR);

    // ---------- 04 颜色 ----------
    txt(doc, "04   颜色", "NotoSansSC-Regular", 17, 300, MUTED, M, -1258);

    var sw = [
        { c: INK, name: "墨", hex: "#12141A", stroke: null },
        { c: ACCENT, name: "橙", hex: "#FF6A1A", stroke: null },
        { c: PAPER, name: "纸", hex: "#F4F4F1", stroke: HAIR }
    ];
    for (var t = 0; t < sw.length; t++) {
        var x = M + t * 310;
        box(doc, -1296, x, 280, 96, sw[t].c, sw[t].stroke);
        txt(doc, sw[t].name, "NotoSansSC-Medium", 17, 100, INK, x, -1422);
        txt(doc, sw[t].hex, "SourceCodeRoman-Light", 16, 120, MUTED, x + 44, -1422);
    }

    // ---------- 页脚 ----------
    box(doc, -1462, M, W - M * 2, 1, HAIR);
    txt(doc, "交付文件", "NotoSansSC-Regular", 16, 200, INK, M, -1498);
    txt(doc, "logo-primary.ai　logo-primary.svg　logo-primary.png　logo-reverse.png",
        "SourceCodeRoman-Light", 14, 60, MUTED, M, -1526);
    txt(doc, "logo-mono-black.png　logo-mono-white.png　app-icon.png　spec-sheet.ai",
        "SourceCodeRoman-Light", 14, 60, MUTED, M, -1548);
    txt(doc, "字体：Source Sans Pro Light · Source Code Pro Medium · Noto Sans SC　（文字已转曲，交付不依赖字体）",
        "NotoSansSC-Light", 13, 40, MUTED, M, -1582);

    var png = OUT.fsName + "/spec-sheet.png";
    var opts = new ExportOptionsPNG24();
    opts.artBoardClipping = true;
    opts.antiAliasing = true;
    opts.transparency = false;
    doc.exportFile(new File(png), ExportType.PNG24, opts);
    doc.saveAs(new File(OUT.fsName + "/spec-sheet.ai"));

    return "OK|" + (new File(png)).length;
})();
