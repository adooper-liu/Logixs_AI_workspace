// 连接自检：清理旧文档 → 新建 1080×1080 文档 → 画图形 → 存 .ai → 按画板导出 PNG
// 注意：Illustrator 的 ExtendScript 没有 JSON 对象，只能返回字符串
#target illustrator

(function () {
    var outDir = new Folder("D:/Logix _aii/work");
    if (!outDir.exists) outDir.create();

    // 关闭之前打开的所有文档（不保存改动）
    for (var d = app.documents.length - 1; d >= 0; d--) {
        app.documents[d].close(SaveOptions.DONOTSAVECHANGES);
    }

    var W = 1080, H = 1080, BLACK = [18, 20, 28], ORANGE = [255, 122, 24], CREAM = [255, 244, 224];

    function rgb(a) { var c = new RGBColor(); c.red = a[0]; c.green = a[1]; c.blue = a[2]; return c; }

    var doc = app.documents.add(DocumentColorSpace.RGB, W, H);
    doc.artboards[0].artboardRect = [0, 0, W, -H];

    // 背景
    var bg = doc.pathItems.rectangle(0, 0, W, H);
    bg.filled = true; bg.stroked = false; bg.fillColor = rgb(BLACK);

    // 圆环（描边）
    var ringR = 300;
    // ellipse(top, left, width, height)：top 是上边缘 y，图形向下延伸
    var ring = doc.pathItems.ellipse(-H / 2 + ringR, W / 2 - ringR, ringR * 2, ringR * 2);
    ring.filled = false; ring.stroked = true; ring.strokeWidth = 44; ring.strokeColor = rgb(ORANGE);
    ring.strokeCap = StrokeCap.ROUNDENDCAP;

    // 中心圆点
    var dotR = 120;
    var dot = doc.pathItems.ellipse(-H / 2 + dotR, W / 2 - dotR, dotR * 2, dotR * 2);
    dot.filled = true; dot.stroked = false; dot.fillColor = rgb(CREAM);

    // 文字
    var textInfo = "ok";
    try {
        var tf = doc.textFrames.add();
        tf.contents = "Illustrator 已连接";
        var attr = tf.textRange.characterAttributes;
        attr.size = 58;
        attr.fillColor = rgb([240, 240, 240]);
        try {
            attr.textFont = app.textFonts.getByName("MicrosoftYaHei");
        } catch (fontErr) {
            attr.textFont = app.textFonts.getByName("SourceHanSansSC-Regular");
        }
        tf.position = [(W - tf.width) / 2, -960];
    } catch (e) {
        textInfo = "text failed: " + e.message;
    }

    var aiPath = outDir.fsName + "/connect-test.ai";
    var pngPath = outDir.fsName + "/connect-test.png";

    doc.saveAs(new File(aiPath));

    var opts = new ExportOptionsPNG24();
    opts.artBoardClipping = true;
    opts.antiAliasing = true;
    opts.transparency = false;
    opts.horizontalScale = 100;
    opts.verticalScale = 100;
    doc.exportFile(new File(pngPath), ExportType.PNG24, opts);

    var pngFile = new File(pngPath);
    return "OK|doc=" + doc.name + "|artboard=" + doc.artboards[0].artboardRect.join(",") +
        "|png=" + pngPath + "|pngBytes=" + (pngFile.exists ? pngFile.length : -1) +
        "|ai=" + aiPath + "|text=" + textInfo;
})();
