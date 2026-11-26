"""Honest evaluation of the French -> English translation mode.

Compares two configurations on the words of test_words.txt:
  - "rag"    : verified lexicon lookup + RAG-guided language model (the LinguaBot configuration)
  - "no_rag" : plain language model, no lexicon, no RAG

Step 1:  python evaluate_translation.py run
         -> creates translation_results.csv
Step 2:  open it (Excel / LibreOffice) and fill the column 'translation_correct'
         with 1 (correct, natural translation) or 0 (wrong or misleading).
         Ask your supervisor or a colleague who speaks English well to check a sample.
         Save as translation_results_rated.csv
Step 3:  python evaluate_translation.py summarize translation_results_rated.csv

Note: for words found in the verified lexicon, the 'rag' configuration answers from the
lexicon (not from the AI). The summary therefore reports each source separately, so you can
state clearly how many words were covered by the lexicon and how the AI performed on the others.
"""
import csv
import os
import sys
import time
from collections import defaultdict

from tutor import get_lexicon_collection, translate_word

WORDS_FILE = "test_words.txt"
RESULTS_FILE = "translation_results.csv"
LEVEL = "A2"


FIELDS = ["id", "french", "mode", "source", "english", "alternatives", "example_en", "note",
          "latency_s", "translation_correct", "comments"]
PAUSE_S = float(os.getenv("EVAL_PAUSE_S", "6"))  # pause after each AI call (free tier: limited calls per minute)


def _load_existing():
    if not os.path.exists(RESULTS_FILE):
        return []
    with open(RESULTS_FILE, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _save(rows):
    rows = sorted(rows, key=lambda r: (int(r["id"]), r["mode"]))
    with open(RESULTS_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def _translate_with_wait(word, lex, mode, max_tries=4):
    """Translate; if the rate limit (429) is reached, wait one minute and try again."""
    for attempt in range(1, max_tries + 1):
        try:
            return translate_word(word, LEVEL, lex, use_rag=(mode == "rag"))
        except Exception as e:
            if "429" in str(e) or "RateLimit" in str(e):
                print(f"   rate limit reached, waiting 65 s (attempt {attempt}/{max_tries})")
                time.sleep(65)
                continue
            raise
    raise RuntimeError("the rate limit persists: try again later (the daily quota may be used up)")


def run():
    """Run the comparison. It can be started again: rows already saved are kept and only missing ones are done."""
    with open(WORDS_FILE, encoding="utf-8") as f:
        words = [line.strip() for line in f if line.strip()]
    lex = get_lexicon_collection()
    rows = _load_existing()
    done = {(int(r["id"]), r["mode"]) for r in rows}
    if done:
        print(f"{len(done)} rows already saved: only the missing rows will be run.")
    for i, word in enumerate(words, 1):
        for mode in ("rag", "no_rag"):
            if (i, mode) in done:
                continue
            try:
                r = _translate_with_wait(word, lex, mode)
            except Exception as e:
                print(f"[{i}/{len(words)}] {mode}: error {e}")
                continue
            rows.append({
                "id": i, "french": word, "mode": mode, "source": r["source"],
                "english": r["english"], "alternatives": ";".join(r["alternatives"]),
                "example_en": r["example_en"], "note": r["note"] or "",
                "latency_s": r["latency"], "translation_correct": "", "comments": "",
            })
            done.add((i, mode))
            _save(rows)
            print(f"[{i}/{len(words)}] {mode} -> {r['english']} ({r['source']})")
            if r["source"] == "ai":
                time.sleep(PAUSE_S)
    missing = [(i, m) for i in range(1, len(words) + 1) for m in ("rag", "no_rag") if (i, m) not in done]
    print(f"\n{len(rows)} of {2 * len(words)} rows saved in {RESULTS_FILE}.")
    if missing:
        print("Missing rows:", ", ".join(f"{i}/{m}" for i, m in missing))
        print("Wait a few minutes and run the same command again: only the missing rows will be done.")
    else:
        print("All rows are present. Now rate the column 'translation_correct'.")


def summarize(path):
    stats = defaultdict(lambda: {"n": 0, "correct": 0})
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            rating = row["translation_correct"].strip()
            if rating not in ("0", "1"):
                continue
            s = stats[(row["mode"], row["source"])]
            s["n"] += 1
            s["correct"] += int(rating)
    if not stats:
        print("No rated rows found. Fill 'translation_correct' with 0 or 1.")
        return
    print(f"{'mode':8} {'source':8} {'rated':>6} {'correct':>9}")
    for (mode, source), s in sorted(stats.items()):
        print(f"{mode:8} {source:8} {s['n']:>6} {s['correct'] / s['n']:>9.0%}")
    print("\nReport these numbers as they are. A small test (about 25 words) shows a tendency, not a proof.")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "run":
        run()
    elif len(sys.argv) >= 3 and sys.argv[1] == "summarize":
        summarize(sys.argv[2])
    else:
        print(__doc__)
