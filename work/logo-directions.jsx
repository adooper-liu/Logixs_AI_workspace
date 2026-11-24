// 三个字标方向（v2）：A 单行双字体 / B 竖排堆叠 / C 小写 + 上标
// 基线对齐用 textFrame.anchor 精确测量，不再靠位置估算
#target illustrator

(function () {
    var OUT = new Folder("D:/Logix _aii/work/logo");
    if (!OUT.exists) OUT.create();

    var W = 1080, H = 1350;
    var CAP = 0.70; // Source 系字体的 cap height / em

    function rgb(r, g, b) { var c = new RGBColor(); c.red = r; c.green = g; c.blue = b; return c; }
    var INK = rgb(18, 20, 26), WHITE = rgb(255, 255, 255), ACCENT = rgb(255, 106, 26);
    var MUTED = rgb(122, 127, 136), MUTED_D = rgb(138, 144, 154);

    function font(candidates) {
        var list = candidates.split(",");
        for (var i = 0; i < list.length; i++) {
            try { return app.textFonts.getByName(list[i].replace(/^\s+|\s+$/g, "")); } catch (e) { }
        }
        throw new Error("no font in: " + candidates);
    }

    // 以基线左下角定位文字，返回宽度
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

    function txtCentered(doc, str, fontList, size, tracking, color, cx, baseline) {
        var tf = txt(doc, str, fontList, size, tracking, color, 0, baseline);
        tf.position = [cx - tf.width / 2, tf.position[1]];
        return tf;
    }

    function box(doc, top, left, w, h, fill) {
        var r = doc.pathItems.rectangle(top, left, w, h);
        r.filled = true; r.stroked = false; r.fillColor = fill;
        return r;
    }

    // 去掉最后一个字符后的字间距，让分隔线宽度更准
    function tightWidth(tf, size, tracking) { return tf.width - size * tracking / 1000; }

    // ---------- A：单行双字体 + 细分隔线 ----------
    function buildA(doc, cx, baseline, s) {
        var size = 96 * s, tag = s > 0.5;
        var fMain = "SourceSansRoman-Semibold", fSub = "SourceCodeRoman-Light,SourceCodeRoman-Medium";

        var t1 = txt(doc, "LOGIXS", fMain, size, 20, INK, 0, baseline);
        var w1 = t1.width;
        var t2 = txt(doc, "PMS", fSub, size * 0.92, 60, INK, 0, baseline);
        var w2 = t2.width;

        var gap = 26 * s, ruleW = Math.max(1.5, 2.4 * s), ruleH = size * CAP;
        var total = w1 + gap + ruleW + gap + w2;
        var x0 = cx - total / 2;

        t1.position = [x0, t1.position[1]];
        box(doc, baseline + ruleH, x0 + w1 + gap, ruleW, ruleH, ACCENT);
        t2.position = [x0 + w1 + gap + ruleW + gap, t2.position[1]];

        if (tag) txtCentered(doc, "让流程更高效", "NotoSansSC-Light", 30 * s, 520, MUTED, cx, baseline - 74 * s);
    }

    // ---------- B：竖排堆叠 + 大字距 ----------
    function buildB(doc, cx, baseline, s) {
        var tag = s > 0.5;
        var t1 = txt(doc, "LOGIXS", "SourceSansRoman-Regular,SourceSansRoman-Light", 104 * s, 520, WHITE, 0, baseline);
        var w1 = tightWidth(t1, 104 * s, 520);
        t1.position = [cx - w1 / 2, t1.position[1]];

        box(doc, baseline - 30 * s, cx - w1 / 2, w1, Math.max(1, 1.4 * s), rgb(58, 63, 74));

        txtCentered(doc, "PMS", "SourceCodeRoman-Medium", 40 * s, 760, ACCENT, cx, baseline - 88 * s);
        if (tag) txtCentered(doc, "让流程更高效", "NotoSansSC-Light", 24 * s, 620, MUTED_D, cx, baseline - 150 * s);
    }

    // ---------- C：小写单词标志 + 橙色上标 ----------
    function buildC(doc, cx, baseline, s) {
        var tag = s > 0.5;
        var t1 = txt(doc, "logixs", "SourceSansRoman-Light", 200 * s, -20, INK, 0, baseline);
        var w1 = t1.width;
        var t2 = txt(doc, "PMS", "SourceCodeRoman-Medium", 52 * s, 320, ACCENT, 0, baseline + 86 * s);
        var w2 = t2.width;

        var gap = 22 * s;
        var total = w1 + gap + w2;
        var x0 = cx - total / 2;
        t1.position = [x0, t1.position[1]];
        t2.position = [x0 + w1 + gap, t2.position[1]];

        if (tag) txtCentered(doc, "让流程更高效", "NotoSansSC-Light", 28 * s, 900, MUTED, cx, baseline - 152 * s);
    }

    // ---------- 缩小测试条 ----------
    function testStrip(doc, builder, isDark) {
        var divider = isDark ? rgb(44, 48, 57) : rgb(212, 210, 204);
        var label = isDark ? MUTED_D : MUTED;
        box(doc, -1128, 90, 900, 1.2, divider);
        txt(doc, "缩小测试", "NotoSansSC-Regular", 18, 220, label, 90, -1170);

        builder(doc, 320, -1258, 0.30);
        txtCentered(doc, "28px", "SourceCodeRoman-Light", 15, 100, ACCENT, 320, -1312);

        builder(doc, 780, -1258, 0.20);
        txtCentered(doc, "18px", "SourceCodeRoman-Light", 15, 100, ACCENT, 780, -1312);
    }

    function makeDoc(fileStem, bg, isDark, builder) {
        for (var i = app.documents.length - 1; i >= 0; i--) {
            app.documents[i].close(SaveOptions.DONOTSAVECHANGES);
        }
        var doc = app.documents.add(DocumentColorSpace.RGB, W, H);
        doc.artboards[0].artboardRect = [0, 0, W, -H];

        box(doc, 0, 0, W, H, bg);
        builder(doc, W / 2, -700, 1);
        testStrip(doc, builder, isDark);

        var aiPath = OUT.fsName + "/" + fileStem + ".ai";
        var pngPath = OUT.fsName + "/" + fileStem + ".png";
        doc.saveAs(new File(aiPath));

        var opts = new ExportOptionsPNG24();
        opts.artBoardClipping = true;
        opts.antiAliasing = true;
        opts.transparency = false;
        opts.horizontalScale = 100;
        opts.verticalScale = 100;
        doc.exportFile(new File(pngPath), ExportType.PNG24, opts);
        return fileStem + ":" + (new File(pngPath)).length;
    }

    var log = [];
    log.push(makeDoc("logo-A", rgb(244, 244, 241), false, buildA));
    log.push(makeDoc("logo-B", rgb(16, 19, 25), true, buildB));
    log.push(makeDoc("logo-C", rgb(255, 255, 255), false, buildC));

    for (var j = app.documents.length - 1; j >= 0; j--) {
        app.documents[j].close(SaveOptions.DONOTSAVECHANGES);
    }
    return "OK|" + log.join("|");
})();
