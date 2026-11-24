// 探测可用字体，返回匹配到的字体名
(function () {
    var patterns = ["Source", "Han", "Noto", "Helvetica", "Inter", "Montserrat", "Roboto",
        "PingFang", "YaHei", "Arial", "Futura", "Gill", "DIN", "Avenir", "Segoe"];
    var out = [];
    var fonts = app.textFonts;
    for (var i = 0; i < fonts.length; i++) {
        var n = fonts[i].name;
        for (var p = 0; p < patterns.length; p++) {
            if (n.toLowerCase().indexOf(patterns[p].toLowerCase()) === 0) {
                out.push(n);
                break;
            }
        }
    }
    return "COUNT=" + out.length + "|" + out.join(";");
})();
