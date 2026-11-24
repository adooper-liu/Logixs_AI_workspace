// 方向 C 的资产包：主标 / 浅底 / 反白 / 单色黑白 / SVG / App 图标
// 文字全部转曲，画板按标志实际边界自动收边
#target illustrator

(function () {
    var OUT = new Folder("D:/Logix _aii/brand");
    if (!OUT.exists) OUT.create();

    var INK = rgb(18, 20, 26), WHITE = rgb(255, 255, 255), ACCENT = rgb(255, 106, 26);
    var PAPER = rgb(244, 244, 241), DARK = rgb(16, 19, 25);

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

    function box(doc, top, left, w, h, fill) {
        var r = doc.pathItems.rectangle(top, left, w, h);
        r.filled = true; r.stroked = false; r.fillColor = fill;
        return r;
    }

    function clearDocs() {
        for (var i = app.documents.length - 1; i >= 0; i--) {
            app.documents[i].close(SaveOptions.DONOTSAVECHANGES);
        }
    }

    function newDoc() {
        var doc = app.documents.add(DocumentColorSpace.RGB, 1200, 800);
        doc.artboards[0].artboardRect = [0, 0, 1200, -800];
        return doc;
    }

    // 方向 C 标志：logixs + 橙色上标 PMS，返回转曲后的元素
    function buildMark(doc, cx, baseline, s, ink, accent) {
        var t1 = txt(doc, "logixs", "SourceSansRoman-Light", 200 * s, -20, ink, 0, baseline);
        var w1 = t1.width;
        var t2 = txt(doc, "PMS", "SourceCodeRoman-Medium", 52 * s, 320, accent, 0, baseline + 86 * s);
        var w2 = t2.width;
        var gap = 22 * s;
        var x0 = cx - (w1 + gap + w2) / 2;

        t1.position = [x0, t1.position[1]];
        t2.position = [x0 + w1 + gap, t2.position[1]];

        var items = [t1.createOutline(), t2.createOutline()];
        return items;
    }

    function boundsOf(items) {
        var l = 1e9, t = -1e9, r = -1e9, b = 1e9;
        for (var i = 0; i < items.length; i++) {
            var gb = items[i].visibleBounds; // left, top, right, bottom
            if (gb[0] < l) l = gb[0];
            if (gb[1] > t) t = gb[1];
            if (gb[2] > r) r = gb[2];
            if (gb[3] < b) b = gb[3];
        }
        return [l, t, r, b];
    }

    function fitArtboard(doc, items, padRatio) {
        var gb = boundsOf(items);
        var pad = (gb[1] - gb[3]) * (padRatio || 0.18);
        doc.artboards[0].artboardRect = [gb[0] - pad, gb[1] + pad, gb[2] + pad, gb[3] - pad];
        return [gb[0] - pad, gb[1] + pad, gb[2] + pad, gb[3] - pad];
    }

    function exportPng(doc, name, transparent) {
        var p = OUT.fsName + "/" + name + ".png";
        var o = new ExportOptionsPNG24();
        o.artBoardClipping = true;
        o.antiAliasing = true;
        o.transparency = !!transparent;
        o.horizontalScale = 100;
        o.verticalScale = 100;
        doc.exportFile(new File(p), ExportType.PNG24, o);
        return (new File(p)).length;
    }

    var log = [];

    // ---------- 1. 主标（透明底 + 纸色底） ----------
    var doc = newDoc();
    var items = buildMark(doc, 600, -420, 1, INK, ACCENT);
    var ab = fitArtboard(doc, items, 0.20);
    log.push("primary-png:" + exportPng(doc, "logo-primary", true));
    doc.saveAs(new File(OUT.fsName + "/logo-primary.ai"));

    // SVG（开发者交付用）
    var svgOpts = new ExportOptionsSVG();
    doc.exportFile(new File(OUT.fsName + "/logo-primary.svg"), ExportType.SVG, svgOpts);

    // 纸色底预览
    var bg1 = box(doc, ab[1], ab[0], ab[2] - ab[0], ab[1] - ab[3], PAPER);
    bg1.zOrder(ZOrderMethod.SENDTOBACK);
    log.push("primary-paper:" + exportPng(doc, "logo-primary-on-paper", false));
    clearDocs();

    // ---------- 2. 反白版 ----------
    doc = newDoc();
    items = buildMark(doc, 600, -420, 1, WHITE, ACCENT);
    ab = fitArtboard(doc, items, 0.20);
    var bg2 = box(doc, ab[1], ab[0], ab[2] - ab[0], ab[1] - ab[3], DARK);
    bg2.zOrder(ZOrderMethod.SENDTOBACK);
    log.push("reverse:" + exportPng(doc, "logo-reverse", false));
    doc.saveAs(new File(OUT.fsName + "/logo-reverse.ai"));
    clearDocs();

    // ---------- 3. 单色版 ----------
    doc = newDoc();
    items = buildMark(doc, 600, -420, 1, rgb(0, 0, 0), rgb(0, 0, 0));
    fitArtboard(doc, items, 0.20);
    log.push("mono-black:" + exportPng(doc, "logo-mono-black", true));
    clearDocs();

    doc = newDoc();
    items = buildMark(doc, 600, -420, 1, WHITE, WHITE);
    fitArtboard(doc, items, 0.20);
    log.push("mono-white:" + exportPng(doc, "logo-mono-white", true));
    clearDocs();

    // ---------- 4. App 图标：i 的字点做衍生符号 ----------
    doc = app.documents.add(DocumentColorSpace.RGB, 1024, 1024);
    doc.artboards[0].artboardRect = [0, 0, 1024, -1024];
    box(doc, 0, 0, 1024, 1024, DARK);

    var dotR = 78, stemW = 156, stemH = 440, gap = 62;
    var totalH = dotR * 2 + gap + stemH;
    var topY = -(1024 - totalH) / 2;
    var cxI = 512;

    var dot = doc.pathItems.ellipse(topY, cxI - dotR, dotR * 2, dotR * 2);
    dot.filled = true; dot.stroked = false; dot.fillColor = ACCENT;

    var stem = doc.pathItems.roundedRectangle(topY - dotR * 2 - gap, cxI - stemW / 2, stemW, stemH, stemW / 2, stemW / 2);
    stem.filled = true; stem.stroked = false; stem.fillColor = WHITE;

    log.push("icon:" + exportPng(doc, "app-icon", false));
    doc.saveAs(new File(OUT.fsName + "/app-icon.ai"));
    clearDocs();

    return "OK|" + log.join("|");
})();
