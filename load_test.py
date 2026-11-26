"""WP6 - load and latency test of the RUNNING backend (start it first, e.g. with lancer_architecture.bat).

    python load_test.py          -> requests answered from the verified lexicon, the session store and the
                                    adaptive engine (measures the platform: API + database + RAG path;
                                    it does NOT consume LLM quota)
    python load_test.py --llm    -> adds a few LLM requests per learner (uses your API quota; the free tier
                                    limits requests per minute, so expect some errors at high concurrency)

Results are printed and saved in logs/load_test.csv: they are the real data for Table 4.6.
"""
import argparse
import csv
import os
import threading
import time

import requests

from lexicon import LEXICON

API = os.getenv("LINGUABOT_API", "http://127.0.0.1:8000")
WORDS = [e["fr"] for e in LEXICON[:40]]


def percentile(values, q):
    v = sorted(values)
    return v[max(0, min(len(v) - 1, int(round(q * (len(v) - 1)))))]


def timed(results, name, fn):
    t0 = time.perf_counter()
    try:
        ok = fn().status_code == 200
    except Exception:
        ok = False
    results.append((name, time.perf_counter() - t0, ok))


def worker(n_requests, results, use_llm):
    s = requests.Session()
    try:
        sid = s.post(API + "/session/start", json={"start_level": "A1"}, timeout=60).json()["session_id"]
    except Exception:
        results.append(("session_start", 0.0, False))
        return
    for i in range(n_requests):
        word = WORDS[i % len(WORDS)]
        timed(results, "translate (lexicon)", lambda: s.post(
            API + "/chat/message", json={"session_id": sid, "text": word, "mode": "translate"}, timeout=120))
        timed(results, "next-item", lambda: s.get(
            API + "/adaptive/next-item", params={"session_id": sid}, timeout=60))
    if use_llm:
        timed(results, "translate (LLM)", lambda: s.post(
            API + "/chat/message", json={"session_id": sid, "text": "parapluie", "mode": "translate"}, timeout=120))
        timed(results, "conversation (LLM)", lambda: s.post(
            API + "/chat/message", json={"session_id": sid, "text": "Yesterday I go to market.",
                                         "mode": "conversation"}, timeout=120))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", action="store_true", help="include LLM requests (uses API quota)")
    ap.add_argument("--levels", default="1,5,10,20", help="concurrent learners, comma separated")
    ap.add_argument("--requests", type=int, default=10, help="requests per learner and type")
    args = ap.parse_args()
    try:
        requests.get(API + "/health", timeout=10).raise_for_status()
    except Exception:
        raise SystemExit("Backend not reachable. Start it first (lancer_architecture.bat).")

    rows = []
    print(f"{'learners':>8} {'requests':>9} {'errors':>7} {'p50 ms':>8} {'p95 ms':>8} {'max ms':>8} {'req/s':>7}")
    for c in [int(x) for x in args.levels.split(",")]:
        results, threads = [], []
        t0 = time.perf_counter()
        for _ in range(c):
            t = threading.Thread(target=worker, args=(args.requests, results, args.llm))
            threads.append(t)
            t.start()
        for t in threads:
            t.join()
        wall = time.perf_counter() - t0
        for kind in sorted({r[0] for r in results}) + ["ALL"]:
            sel = [r for r in results if kind == "ALL" or r[0] == kind]
            lat = [r[1] * 1000 for r in sel]
            errs = sum(1 for r in sel if not r[2])
            row = {"concurrent_learners": c, "request_type": kind, "requests": len(sel), "errors": errs,
                   "p50_ms": round(percentile(lat, 0.5)), "p95_ms": round(percentile(lat, 0.95)),
                   "max_ms": round(max(lat)), "throughput_rps": round(len(sel) / wall, 1)}
            rows.append(row)
            if kind == "ALL":
                print(f"{c:>8} {len(sel):>9} {errs:>7} {row['p50_ms']:>8} {row['p95_ms']:>8} "
                      f"{row['max_ms']:>8} {row['throughput_rps']:>7}")
    os.makedirs("logs", exist_ok=True)
    with open(os.path.join("logs", "load_test.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("\nDetails per request type saved in logs/load_test.csv")


if __name__ == "__main__":
    main()
