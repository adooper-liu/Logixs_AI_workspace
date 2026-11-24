#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Ollama 补充基准：thinking 开关 / 并发吞吐 / embedding 性能
"""
import json
import time
import sys
import threading
import urllib.request

HOST = "http://localhost:11434"
PROMPT = "用三句话介绍量子纠缠的基本概念。"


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


def tps_of(res):
    ec = res.get("eval_count", 0) or 0
    ed = res.get("eval_duration", 0) or 0
    return ec / (ed / 1e9) if ed else 0.0, ec


def test_thinking_off(model):
    """对比 thinking 开/关，num_predict 给足 512"""
    print("\n--- %s : thinking toggle (num_predict=512) ---" % model)
    out = {}
    for think in (True, False):
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": PROMPT}],
            "stream": False,
            "think": think,
            "options": {"num_predict": 512, "temperature": 0.6},
        }
        try:
            t0 = time.time()
            res = post("/api/chat", payload)
            wall = time.time() - t0
            tps, ec = tps_of(res)
            msg = res.get("message", {}) or {}
            c = len(msg.get("content", "") or "")
            th = len(msg.get("thinking", "") or "")
            print("  think=%-5s eval=%3d %6.2f tok/s  content %4dch  thinking %4dch  %s"
                  % (think, ec, tps, c, th, res.get("done_reason", "")))
            out[think] = {"tps": tps, "content": c, "thinking": th}
        except Exception as e:
            print("  think=%-5s FAIL %s" % (think, e))
    return out


def test_concurrency(model, n=4):
    """n 个并发请求，测吞吐（总 token / 总墙钟时间）"""
    print("\n--- %s : concurrency x%d ---" % (model, n))
    results = []
    lock = threading.Lock()

    def worker():
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": "说十个字。"}],
            "stream": False,
            "think": False,
            "options": {"num_predict": 64, "temperature": 0.5},
        }
        try:
            t0 = time.time()
            res = post("/api/chat", payload)
            wall = time.time() - t0
            tps, ec = tps_of(res)
            with lock:
                results.append({"ok": True, "wall": wall, "tokens": ec, "tps": tps})
        except Exception as e:
            with lock:
                results.append({"ok": False, "err": str(e)})

    threads = [threading.Thread(target=worker) for _ in range(n)]
    t_all = time.time()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    total_wall = time.time() - t_all

    ok = [r for r in results if r["ok"]]
    total_tokens = sum(r["tokens"] for r in ok)
    agg_tps = total_tokens / total_wall if total_wall else 0
    print("  success %d/%d  total %d tok in %.2fs  aggregate %.2f tok/s"
          % (len(ok), n, total_tokens, total_wall, agg_tps))
    if ok:
        print("  per-request avg %.2f tok/s, wall avg %.2fs"
              % (sum(r["tps"] for r in ok) / len(ok),
                 sum(r["wall"] for r in ok) / len(ok)))
    return {"n": n, "ok": len(ok), "agg_tps": agg_tps}


def test_prompt_eval(model):
    """长 prompt 的预填充速度"""
    print("\n--- %s : prompt prefill ---" % model)
    long_text = ("量子纠缠是一种量子力学现象。这段文字用于测试预填充速度。" * 60)
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": long_text}],
        "stream": False,
        "think": False,
        "options": {"num_predict": 8, "temperature": 0.3},
    }
    try:
        res = post("/api/chat", payload)
        pc = res.get("prompt_eval_count", 0) or 0
        pd = res.get("prompt_eval_duration", 0) or 0
        pp = pc / (pd / 1e9) if pd else 0
        print("  prompt %d tok | prefill %6.2f tok/s | %.2fs"
              % (pc, pp, pd / 1e9))
        return {"prompt_tokens": pc, "prefill_tps": pp}
    except Exception as e:
        print("  FAIL:", e)
        return None


def test_embedding(model):
    """embedding 模型：单条 + 批量"""
    print("\n--- embedding: %s ---" % model)
    texts = ["量子纠缠", "机器学习", "自然语言处理", "深度学习", "人工智能"]
    # 单条
    try:
        t0 = time.time()
        r1 = post("/api/embed", {"model": model, "input": texts[0]})
        d1 = time.time() - t0
        dim = len(r1.get("embeddings", [[]])[0])
        print("  single: %.3fs  dim=%d" % (d1, dim))
    except Exception as e:
        print("  single FAIL:", e)
        return None
    # 批量
    try:
        t0 = time.time()
        r2 = post("/api/embed", {"model": model, "input": texts})
        d2 = time.time() - t0
        n = len(r2.get("embeddings", []))
        print("  batch x%d: %.3fs  (%.1f ms/text)" % (n, d2, d2 / n * 1000))
        return {"dim": dim, "batch_s": d2}
    except Exception as e:
        print("  batch FAIL:", e)
        return None


def main():
    print("Ollama supplementary benchmark")
    try:
        tags = get("/api/tags")
    except Exception as e:
        print("ERROR:", e)
        sys.exit(1)
    installed = {m["name"]: m for m in tags.get("models", [])}

    chat_models = ["qwen3.5:9b-dsh", "qwen3.5:9b", "ornith-1.5:9b"]
    emb_models = ["nomic-embed-text:latest", "embeddinggemma-2:440m"]

    summary = {"thinking": {}, "concurrency": {}, "prefill": {}, "embedding": {}}

    for m in chat_models:
        if m not in installed:
            print("skip:", m)
            continue
        summary["thinking"][m] = test_thinking_off(m)
        summary["concurrency"][m] = test_concurrency(m, n=4)
        summary["prefill"][m] = test_prompt_eval(m)

    for m in emb_models:
        if m not in installed:
            print("skip:", m)
            continue
        summary["embedding"][m] = test_embedding(m)

    print("\n" + "#" * 62)
    print("SUMMARY JSON")
    print("#" * 62)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
