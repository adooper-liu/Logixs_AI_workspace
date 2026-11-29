r"""
ApparelGate · 服装厂工艺体系判定引擎
把 Excel 里的 R1~R11 红线、W1~W14 立库判据、Gate-3 校验、最终判定从公式迁到代码。
与 Excel 互补：Excel 继续当"填数入口 + 打印评审"，本引擎做可测试、可审计的判定。

用法：
  python engine.py evaluate sample_input.json           # 评估并打印报告
  python engine.py evaluate sample_input.json --md out  # 报告另存 markdown
  python engine.py selftest                             # 规则自检（全部用例须过）
"""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RULES = json.loads((ROOT / "rules.json").read_text(encoding="utf-8"))
P = RULES["params"]

FLOW_DEVICES = ("自动吊挂+RFID", "AS/RS立体仓+AGV")
QUILT_DEVICES = ("全自动充绒机", "智能绗缝机")


def is_flow_device(device: str) -> bool:
    return device in FLOW_DEVICES or "立库" in (device or "")


def n(v):
    """Excel N() 语义：非数→0。"""
    if v is None or v == "":
        return 0
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0


# ── ROI 计算（对齐 Excel C17~C54 公式）──────────────────────────
def compute_roi(inp: dict) -> dict:
    price = n(inp.get("machine_price"))
    tco = price * P["tco_factor"] + n(inp.get("install_loss"))
    invest = tco
    # 年折旧 = tco / P["depreciation_years"]；年维护 = price * P["maintenance_rate"]
    # （规则源保留参数；当前 ROI 口径未采用，见 rules.json params）
    labor = (n(inp.get("labor_saved")) * P["labor_rate_per_hour"]
             * P["hours_per_day"] * P["work_days_per_year"])
    defect = n(inp.get("defect_count")) * P["defect_unit_cost"] * n(inp.get("defect_drop") or 0.6)
    rework = n(inp.get("rework_count")) * P["rework_unit_cost"] * n(inp.get("rework_drop") or 0.7)
    capacity = n(inp.get("capacity_add")) * n(inp.get("capacity_margin"))  # ④产能增量：保守不计入
    conservative = labor + (defect + rework) * 0.5          # ★A = ① + (②+③)×0.5
    optimistic = labor + defect + rework + capacity         # B = ①+②+③+④
    static_months = 999 if conservative <= 0 else invest / conservative * 12
    opt_months = 999 if optimistic <= 0 else invest / optimistic * 12
    vendor = n(inp.get("vendor_months"))
    vendor_disc = vendor * P["vendor_discount"] if vendor > 0 else None
    # 采用值口径（Excel D52 注释）：保守静态 与 折后厂商值 取大者；厂商值缺省→仅取保守静态
    # ⚠ Excel C52 公式实为 MAX(C46,C49)（C46 空格、C49=乐观）→ 与注释不符，已记录待修
    adopted = max(static_months, vendor_disc) if vendor_disc else static_months
    if conservative > 0:
        npv5 = -invest + sum(conservative / ((1 + P["discount_rate"]) ** y) for y in range(1, 6))
    else:
        npv5 = -invest
    return {
        "tco": tco, "invest": invest, "annual_conservative": conservative,
        "annual_optimistic": optimistic, "static_payback_months": static_months,
        "optimistic_payback_months": opt_months, "vendor_months": vendor,
        "vendor_discounted": vendor_disc, "adopted_payback_months": adopted,
        "npv5": npv5, "annual_roi": conservative / invest if invest else 0,
    }


# ── 红线评估（对齐 Excel R1~R11）────────────────────────────────
def eval_redlines(inp: dict, roi: dict) -> list:
    hits = []
    device = inp.get("device", "")
    cat = inp.get("category", "")
    price = n(inp.get("machine_price"))
    fa_ok = inp.get("first_article_ok")
    card_ok = inp.get("process_card_ok")

    def hit(rid, name, detail, conservative=False):
        hits.append({"id": rid, "name": name, "detail": detail,
                     "conservative": conservative})

    if n(roi["adopted_payback_months"]) > P["roi_caution_months"]:
        hit("R1", RULES["redlines"][0]["name"],
            f"采用回本 {roi['adopted_payback_months']:.1f} 月 > 22")
    no_gain = (n(inp.get("defect_count")) == 0 and n(inp.get("rework_count")) == 0
               and n(inp.get("labor_saved")) == 0)
    if no_gain:
        hit("R2", "无本品类台账支撑", "三项收益基数全 0")
    if device in QUILT_DEVICES and cat != "羽绒/工装":
        hit("R3", "非羽绒厂申充绒/绗缝", f"品类={cat}")
    if device in FLOW_DEVICES and (fa_ok != "是" or card_ok != "是"):
        hit("R4", "上吊挂/智能仓但无首件确认或工艺卡", f"首件={fa_ok} 工艺卡={card_ok}")
    if n(roi["tco"]) < price:
        hit("R5", "用裸机价报审（TCO<裸机价）", "TCO 系数未计")
    mw = inp.get("match_warning", "")
    if mw and str(mw).startswith("⚠"):
        hit("R6", "品类与设备不匹配（含混线未分区）", str(mw))
    if inp.get("line_mode") == "混线未分区" and (fa_ok != "是" or card_ok != "是"):
        hit("R7", "混线未分区且缺首件确认+工艺卡", "")
    if n(inp.get("weak_dims")) >= P["r8_weak_dims_threshold"] and price > 0:
        hit("R8", "十维短板≥4 且申硬件", f"短板 {inp.get('weak_dims')} 维")
    # R9：T 值缺失 → 保守不批（申硬件时）
    t1 = inp.get("T1", "")
    t3 = inp.get("T3", "")
    t8 = n(inp.get("T8"))
    if price > 0:
        if t1 == "":
            hit("R9", "处于第一级/无工艺底座仍申硬件",
                "未接入采集表（T1 缺）：按保守处理", conservative=True)
        elif t1 == "第一级" or t3 != "通过" or t8 > 0:
            hit("R9", "处于第一级/无工艺底座仍申硬件",
                f"级别={t1} Gate1={t3} 协同拦截={t8}")
    # R10：流转/立库类
    if is_flow_device(device):
        t4 = inp.get("T4", "")
        t11 = n(inp.get("T11"))
        t11_raw = inp.get("T11", "")
        whv = inp.get("warehouse_verdict", "")
        if t4 == "" or t11_raw == "":
            hit("R10", "申流转/立库但 T 值未接入", "T4/T11 缺：按保守处理", conservative=True)
        else:
            if t4 != "通过" or t11 < P["gate3_process_cards_min"]:
                hit("R10", "Gate-2 未过或工艺卡<20", f"Gate2={t4} 工艺卡={t11}")
            elif whv and not str(whv).startswith(("✅", "通过")):
                # 立库判定结论进入 R10：Excel C85 口径 = 含"立库"或属于流转设备全集（含 AS/RS）
                hit("R10", "立库准入未过", str(whv))
    # R11
    t12 = inp.get("T12", "")
    if t12 and "❌" in str(t12) and price > 0:
        hit("R11", "客户侧未准入仍按出口大单立项", str(t12)[:40])
    return hits


# ── 立库 W1~W14（对齐 Excel D73:D86）────────────────────────────
def eval_warehouse(inp: dict, roi: dict) -> dict:
    device = inp.get("device", "")
    if not ("立库" in device or device in FLOW_DEVICES):
        return {"verdict": "通过（非立库申报）", "items": []}
    items = []
    def add(wid, name, status, note=""):
        items.append({"id": wid, "name": name, "status": status, "note": note})
    t1 = inp.get("T1", "")
    w1_status = ("通过" if t1 in ("第二级", "第三级")
                 else ("⚠ 未接入" if not t1 else "❌ 仍在第一级"))
    add("W1", "当前工艺级别", w1_status,
        "第一级工艺卡没固化，立库只把乱料送得更快")
    t4 = inp.get("T4", "")
    w2 = ("通过" if t4 == "通过" else ("⚠ 未接入" if not t4 else "❌ Gate-2 未过"))
    add("W2", "Gate-2 专机投入", w2)
    t9 = inp.get("T9", "")
    w3 = ("通过" if t9 == "是" else ("⚠ 未接入" if not t9 else "❌ 无唯一码=数据无锚点"))
    add("W3", "一扎一码已实装", w3)
    t10 = inp.get("T10", "")
    w4 = ("通过" if t10 == "是" else ("⚠ 未接入" if not t10 else "❌ 立库出料接不进产线"))
    add("W4", "载具唯一码", w4)
    t11 = n(inp.get("T11"))
    add("W5", "工艺卡覆盖工序数", "通过" if t11 >= P["gate3_process_cards_min"] else "❌ 不足 20")
    w6 = n(inp.get("w_sku")) > P["warehouse_sku_min"]
    add("W6", "辅料SKU数", "通过" if w6 else "❌ 人工货架更快更省")
    w7 = n(inp.get("w_kits")) > P["warehouse_monthly_kits_min"]
    add("W7", "月齐套单数", "通过" if w7 else "❌ 量不足")
    w8_ok = 0 < n(inp.get("w_search_ratio")) <= P["warehouse_search_ratio_max"]
    add("W8", "找料工时占比", "通过" if w8_ok else "❌")
    def wh_verdict(val, limit_max, unit):
        """W9~W11 同构判定：未填 ⚠ / 通过 / 超基线 ⚠。"""
        if not val:
            return "⚠ 未填"
        return "通过" if val <= limit_max else f"⚠ 基线过高（>{limit_max}{unit}）"

    t13 = n(inp.get("T13"))
    add("W9", "平均找料分钟", wh_verdict(t13, P["warehouse_find_time_max"], "分钟"))
    t14 = n(inp.get("T14"))
    add("W10", "齐套等待分钟", wh_verdict(t14, P["warehouse_kit_wait_max"], "分钟"))
    t15 = n(inp.get("T15"))
    w11 = ("⚠ 未填" if not t15
           else ("通过" if t15 <= P["warehouse_changeover_max"]
                 else "❌ >2小时，立库放大换款损失"))
    add("W11", "换款时间分钟", w11)
    t12r = n(inp.get("w_rush_ratio"))
    w12 = ("⚠ 未填" if not t12r
           else ("通过" if t12r >= P["warehouse_rush_ratio_min"] else "⚠ 大单厂暂缓"))
    add("W12", "小单快反占比", w12)
    if "AS/RS" in device:
        add("W13", "档位匹配", "❌ 面料高位库·代工成衣厂不成立")
    else:
        add("W13", "档位匹配", "通过")
    pb = n(roi["adopted_payback_months"])
    w14 = ("⚠ 回本期待算" if pb <= 0
           else ("通过" if pb <= P["warehouse_roi_months"] else "❌ >22 个月"))
    add("W14", "回本期", w14)
    fails = [i for i in items if i["status"].startswith("❌")]
    warns = [i for i in items if i["status"].startswith("⚠")]
    if fails:
        verdict = f"不批 → {fails[0]['id']} {fails[0]['name']} 未过"
    elif warns:
        verdict = f"暂缓：{len(warns)} 项待补（保守不批）"
    else:
        verdict = "✅ 立库准入通过（仍需回本≤22个月）"
    return {"verdict": verdict, "items": items}


# ── Gate-3（对齐 PLM⑩页）────────────────────────────────────────
def eval_gate3(inp: dict) -> dict:
    checks = [
        ("工艺卡覆盖TOP20", n(inp.get("plm_process_cards")) >= P["gate3_process_cards_min"]),
        ("标准工时库已建", n(inp.get("plm_gst_ready")) > 0),
        ("一扎一码", inp.get("T9") == "是"),
        ("载具唯一码", inp.get("T10") == "是"),
        ("A/B/C已全分级", inp.get("plm_abc_done") == "是"),
        ("款号唯一/不复用", inp.get("plm_style_unique") == "是"),
        ("BOM款+色维度", inp.get("plm_bom_color") == "是"),
        ("工序卡单源录入", inp.get("plm_single_source") == "是"),
        ("ECN会签生效", inp.get("plm_ecn_signed") == "是"),
        ("版次冻结旧版", inp.get("plm_version_freeze") == "是"),
        ("跨表T值一致",
         inp.get("T9") == inp.get("plm_t9_side") and inp.get("T10") == inp.get("plm_t10_side")),
    ]
    ok = sum(1 for _, v in checks if v)
    missing = [k for k, v in checks if not v]
    if ok >= 10:
        verdict = f"✅ Gate-3 通过（达标 {ok}/11）"
    else:
        verdict = f"❌ 未通过·禁止上MES/APS（达标 {ok}/11）"
    return {"verdict": verdict, "passed": ok, "total": 11, "missing": missing}


# ── 最终判定（对齐 Excel C92）───────────────────────────────────
def final_verdict(hits, roi):
    if hits:
        first = hits[0]
        cons = "（保守处理）" if first.get("conservative") else ""
        return f"不批 → {first['id']} {first['name']}{cons}"
    pb = n(roi["adopted_payback_months"])
    if pb <= P["roi_approve_months"]:
        return "可批（保守回本≤15个月）"
    if pb <= P["roi_caution_months"]:
        return "谨慎：董事长特批+分期付款"
    return ">22个月：不立"


# ── 主入口 ──────────────────────────────────────────────────────
def evaluate(inp: dict) -> dict:
    roi = compute_roi(inp)
    # 立库判定先行（R10 第三分支引用其结论，对齐 Excel C87 先算、B68 后引用的顺序）
    wh = eval_warehouse(inp, roi)
    inp = {**inp, "warehouse_verdict": wh["verdict"]}
    hits = eval_redlines(inp, roi)
    g3 = eval_gate3(inp)
    return {
        "meta": {"engine": "ApparelGate 1.0", "ts": datetime.now().isoformat(timespec="seconds")},
        "input": inp, "roi": roi, "redline_hits": hits,
        "warehouse": wh, "gate3": g3,
        "final_verdict": final_verdict(hits, roi),
    }


def render_md(report: dict) -> str:
    r, i = report["roi"], report["input"]
    L = [f"# 设备立项判定报告 · {i.get('device','?')}（{i.get('category','?')}）",
         f"> 引擎 ApparelGate 1.0 ｜ {report['meta']['ts']} ｜ 规则源：ROI已修复版 Excel",
         "",
         f"## ★最终判定：**{report['final_verdict']}**", ""]
    L += ["## ROI（保守口径）", "| 项 | 值 |", "|---|---|",
          f"| TCO（裸机×{P['tco_factor']}） | {r['tco']:,.0f} 元 |",
          f"| 保守年收益 A | {r['annual_conservative']:,.0f} 元 |",
          f"| 静态回本 / 乐观 / 采用 | {r['static_payback_months']:.1f} "
          f"/ {r['optimistic_payback_months']:.1f} / **{r['adopted_payback_months']:.1f} 月** |",
          f"| 5年NPV | {r['npv5']:,.0f} 元 |", ""]
    if report["redline_hits"]:
        L += ["## 红线命中", "| 红线 | 名称 | 说明 |", "|---|---|---|"]
        for h in report["redline_hits"]:
            mark = "（保守处理）" if h["conservative"] else ""
            L.append(f"| {h['id']}{mark} | {h['name']} | {h['detail']} |")
    else:
        L += ["## 红线命中", "无（R1~R11 全过）"]
    if report["warehouse"]["items"]:
        L += ["", "## 立库准入 W1~W14", "| 判据 | 状态 | 说明 |", "|---|---|---|"]
        for w in report["warehouse"]["items"]:
            L.append(f"| {w['id']} {w['name']} | {w['status']} | {w['note']} |")
        L += ["", f"**立库判定**：{report['warehouse']['verdict']}"]
    L += ["", "## Gate-3（PLM 工艺真源）", f"{report['gate3']['verdict']}"]
    if report["gate3"]["missing"]:
        L.append(f"缺口：{'、'.join(report['gate3']['missing'])}")
    L += ["", "---",
          "*本报告由代码引擎生成；Excel 评审卡如与引擎结论冲突，"
          "以引擎规则版本为准并回查 rules.json。*"]
    return "\n".join(L)


def selftest():
    cases = []
    # 用例1：常规专机（激光开袋机，男装，有台账）→ 应可批或谨慎
    # 用例4：R9 保守（T1 缺 + 申硬件）→ 不批
    r1 = evaluate({"category": "男装", "device": "激光开袋机", "machine_price": 380000,
                   "labor_saved": 6, "defect_count": 2400, "rework_count": 4000,
                   "vendor_months": 5,  # 基准库：激光开袋机厂商宣称 5 月
                   "weak_dims": 1, "T1": "第二级", "T3": "通过", "T8": 0})
    assert r1["final_verdict"].startswith(("可批", "谨慎")), r1["final_verdict"]
    cases.append(("常规专机通过", r1["final_verdict"]))
    # 用例2：R3 非羽绒厂充绒机（充绒机回本天然慢，堆足收益量让 R1 不抢跑）→ R3 拦截
    r2 = evaluate({"category": "男装", "device": "全自动充绒机", "machine_price": 300000,
                   "labor_saved": 8, "defect_count": 4000, "rework_count": 6000,
                   "vendor_months": 5, "weak_dims": 1})
    assert "R3" in r2["final_verdict"], (r2["final_verdict"], r2["roi"]["adopted_payback_months"])
    cases.append(("R3 拦截", r2["final_verdict"]))
    # 用例3：R1 回本期超限 → 不批
    r3 = evaluate({"category": "男装", "device": "激光开袋机", "machine_price": 3800000,
                   "labor_saved": 1, "defect_count": 100, "rework_count": 100, "weak_dims": 1})
    assert "R1" in r3["final_verdict"], r3["final_verdict"]
    cases.append(("R1 拦截", r3["final_verdict"]))
    # 用例4：R9 保守（T1 缺 + 申硬件）→ 不批
    inp4 = {"category": "男装", "device": "激光开袋机", "machine_price": 380000,
            "labor_saved": 6, "defect_count": 2400, "rework_count": 4000,
            "vendor_months": 5, "weak_dims": 1}  # 不给 T1 → 保守不批
    r4b = evaluate(inp4)
    assert "R9" in r4b["final_verdict"] and "保守" in r4b["final_verdict"], r4b["final_verdict"]
    cases.append(("R9 保守拦截", r4b["final_verdict"]))
    # 用例5：AS/RS 面料高位库 → W13 否决（R1 会同时命中，断言只看 R10/W13 存在）
    r5 = evaluate({"category": "男装", "device": "AS/RS立体仓+AGV", "machine_price": 2000000,
                   "labor_saved": 20, "defect_count": 5000, "rework_count": 8000, "weak_dims": 1,
                   "T1": "第三级", "T3": "通过", "T4": "通过", "T9": "是", "T10": "是",
                   "T11": 25, "w_sku": 800, "w_kits": 300, "w_search_ratio": 0.1,
                   "T13": 8, "T14": 20, "T15": 90, "w_rush_ratio": 0.4,
                   "first_article_ok": "是", "process_card_ok": "是"})
    assert any(h["id"] == "R10" for h in r5["redline_hits"]), r5["final_verdict"]
    assert "W13" in r5["warehouse"]["verdict"], r5["warehouse"]["verdict"]
    cases.append(("W13 档位否决", r5["warehouse"]["verdict"]))
    # 用例6：辅料箱式立库全过 → 立库通过 + 可批/谨慎
    # 收益要撑起 22 月内回本：900000×1.28=115.2万 → 年收益需≥62万 → 10人 + 台账量大
    r6 = evaluate({"category": "男装", "device": "辅料箱式立库", "machine_price": 900000,
                   "labor_saved": 10, "defect_count": 4000, "rework_count": 6000, "weak_dims": 1,
                   "T1": "第三级", "T3": "通过", "T4": "通过", "T9": "是", "T10": "是",
                   "T11": 25, "w_sku": 800, "w_kits": 300, "w_search_ratio": 0.1,
                   "T13": 8, "T14": 20, "T15": 90, "w_rush_ratio": 0.4,
                   "first_article_ok": "是", "process_card_ok": "是"})
    assert r6["warehouse"]["verdict"].startswith("✅"), r6["warehouse"]["verdict"]
    assert not r6["final_verdict"].startswith("不批"), r6["final_verdict"]
    cases.append(("辅料立库放行", r6["final_verdict"]))
    # 用例7：Gate-3 未达标 → 禁上 MES
    g = eval_gate3({"T9": "是", "T10": "否"})
    assert "❌" in g["verdict"]
    cases.append(("Gate-3 未过", g["verdict"]))
    print("自检通过：")
    for name, v in cases:
        print(f"  ✓ {name} → {v}")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "selftest":
        selftest()
    elif len(sys.argv) >= 3 and sys.argv[1] == "evaluate":
        inp = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        rep = evaluate(inp)
        print(render_md(rep))
        if "--md" in sys.argv:
            out = Path(sys.argv[sys.argv.index("--md") + 1])
            out.write_text(render_md(rep), encoding="utf-8")
            print(f"\n[报告已存 {out}]")
    else:
        print(__doc__)
