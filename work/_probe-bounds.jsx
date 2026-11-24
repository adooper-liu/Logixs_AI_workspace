// 探测 geometricBounds 的坐标约定与文字基线位置
(function () {
    for (var i = app.documents.length - 1; i >= 0; i--) app.documents[i].close(SaveOptions.DONOTSAVECHANGES);
    var doc = app.documents.add(DocumentColorSpace.RGB, 500, 500);
    doc.artboards[0].artboardRect = [0, 0, 500, -500];

    var r = doc.pathItems.rectangle(-100, 50, 200, 300); // top=-100 left=50 w=200 h=300
    var out = [];
    out.push("rect_gb=" + r.geometricBounds.join(","));

    var tf = doc.textFrames.add();
    tf.contents = "LOGIXS";
    var ca = tf.textRange.characterAttributes;
    ca.textFont = app.textFonts.getByName("SourceSansRoman-Semibold");
    ca.size = 96;
    tf.position = [0, -620];
    out.push("tf_pos=" + tf.position.join(","));
    out.push("tf_gb=" + tf.geometricBounds.join(","));
    out.push("tf_w_h=" + tf.width.toFixed(1) + "," + tf.height.toFixed(1));

    doc.close(SaveOptions.DONOTSAVECHANGES);
    return "OK|" + out.join("|");
})();
