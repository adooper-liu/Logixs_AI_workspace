#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Ollama 性能基准测试（正确口径版）
核心指标：tokens/s = eval_count / eval_duration（官方 API 返回值）
不依赖字符数，对中文/thinking 模型均准确。
"""
import json
import time
import sys
import urllib.request

HOST = "http://localhost:11434"
PROMPT = "用三句话介绍量子纠缠的基本概念。"
NUM_PREDICT = 200
ROUNDS = 3

CHAT_MODELS = ["qwen3.5:9b-dsh", "qwen3.5:9b", "ornith-1.5:9b"]


def post(path, payload, timeout=300):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        HOST + path, data=data,
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def get(path, timeout=15):
    with urllib.request.urlopen(HOST + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def run_once(model):
    """单次推理，返回官方计时字段"""
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": PROMPT}],
        "stream": False,
        "options": {"num_predict": NUM_PREDICT, "temperature": 0.6},
    }
    t0 = time.time()
    res = post("/api/chat", payload)
    wall = time.time() - t0

    eval_count = res.get("eval_count", 0)
    eval_ns = res.get("eval_duration", 0) or 0
    load_ns = res.get("load_duration", 0) or 0
    prompt_ns = res.get("prompt_eval_duration", 0) or 0
    total_ns = res.get("total_duration", 0) or 0

    tps = (eval_count / (eval_ns / 1e9)) if eval_ns else 0.0
    msg = res.get("message", {}) or {}
    content = msg.get("content", "") or ""
    thinking = msg.get("thinking", "") or ""

    return {
        "eval_count": eval_count,
        "tps": tps,
        "wall": wall,
        "load_s": load_ns / 1e9,
        "prompt_s": prompt_ns / 1e9,
        "total_s": total_ns / 1e9,
        "content_chars": len(content),
        "thinking_chars": len(thinking),
        "done_reason": res.get("done_reason", ""),
    }


def bench(model):
    print("\n" + "=" * 62)
    print("MODEL:", model)
    print("=" * 62)
    # 预热（加载权重，不计入成绩）
    print("  warmup ...", end=" ", flush=True)
    try:
        w = run_once(model)
    except Exception as e:
        print("FAIL:", e)
        return None
    print("ok  (load %.2fs)" % w["load_s"])

    runs = []
    for i in range(ROUNDS):
        try:
            r = run_once(model)
        except Exception as e:
            print("  round %d FAIL: %s" % (i + 1, e))
            continue
        runs.append(r)
        print("  round %d: eval=%d tok | %.2f tok/s | wall %.2fs | "
              "content %dch / thinking %dch | %s"
              % (i + 1, r["eval_count"], r["tps"], r["wall"],
                 r["content_chars"], r["thinking_chars"], r["done_reason"]))

    if not runs:
        return None

    tps_vals = sorted(x["tps"] for x in runs)
    med = tps_vals[len(tps_vals) // 2]
    best_tps = max(tps_vals)
    avg = sum(tps_vals) / len(tps_vals)
    avg_eval = sum(x["eval_count"] for x in runs) / len(runs)

    print("  --- summary: median %.2f / avg %.2f / best %.2f tok/s "
          "(avg %d tok/run)" % (med, avg, best_tps, avg_eval))
    return {
        "model": model,
        "median_tps": med,
        "avg_tps": avg,
        "best_tps": best_tps,
        "avg_eval": avg_eval,
    }


def main():
    print("Ollama performance benchmark")
    print("host:", HOST, "| num_predict:", NUM_PREDICT, "| rounds:", ROUNDS)

    # 服务检查
    try:
        tags = get("/api/tags")
    except Exception as e:
        print("ERROR: cannot reach ollama:", e)
        sys.exit(1)

    installed = [m["name"] for m in tags.get("models", [])]
    print("installed:", ", ".join(installed))

    targets = [m for m in CHAT_MODELS if m in installed]
    missing = [m for m in CHAT_MODELS if m not in installed]
    if missing:
        print("skip (not installed):", ", ".join(missing))

    results = []
    for m in targets:
        r = bench(m)
        if r:
            results.append(r)

    print("\n" + "#" * 62)
    print("FINAL RANKING (median tokens/s)")
    print("#" * 62)
    results.sort(key=lambda x: x["median_tps"], reverse=True)
    for i, r in enumerate(results, 1):
        print("  %d. %-20s %7.2f tok/s   (avg %.2f, best %.2f)"
              % (i, r["model"], r["median_tps"], r["avg_tps"], r["best_tps"]))

    print("\ngrading: >=50 excellent | 30-50 good | 15-30 fair | <15 slow")
    if results:
        print("\nJSON:", json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
