// 探测 point text 的 anchor（基线起点）是否可读可写
(function () {
    for (var i = app.documents.length - 1; i >= 0; i--) app.documents[i].close(SaveOptions.DONOTSAVECHANGES);
    var doc = doc || app.documents.add(DocumentColorSpace.RGB, 500, 500);
    doc.artboards[0].artboardRect = [0, 0, 500, -500];

    var out = [];
    var tf = doc.textFrames.add();
    tf.contents = "LOGIXS";
    var ca = tf.textRange.characterAttributes;
    ca.textFont = app.textFonts.getByName("SourceSansRoman-Semibold");
    ca.size = 96;
    tf.position = [0, -620];
    try { out.push("anchor1=" + tf.anchor.join(",")); } catch (e) { out.push("anchor read err: " + e.message); }
    try {
        tf.anchor = [100, -700];
        out.push("anchor2=" + tf.anchor.join(","));
        out.push("pos2=" + tf.position.join(","));
    } catch (e) { out.push("anchor write err: " + e.message); }

    doc.close(SaveOptions.DONOTSAVECHANGES);
    return "OK|" + out.join("|");
})();
