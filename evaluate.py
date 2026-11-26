"""Small, honest evaluation: RAG vs no RAG on learner sentences.

Step 1 - run the tutor on every sentence of test_sentences.txt, with and without RAG:
    python evaluate.py run
  -> creates results.csv

Step 2 - open results.csv (Excel / LibreOffice). For each row, fill the column
  'explanation_correct' with 1 (the explanation is correct) or 0 (wrong or misleading).
  Ideally let your supervisor or a colleague check a sample of rows too.
  Save the file as results_rated.csv.

Step 3 - compute the real numbers for your report:
    python evaluate.py summarize results_rated.csv
"""
import csv
import sys
from collections import defaultdict

from tutor import get_collection, retrieve, tutor_turn

SENTENCES_FILE = "test_sentences.txt"
RESULTS_FILE = "results.csv"
LEVEL = "A2"


def run():
    with open(SENTENCES_FILE, encoding="utf-8") as f:
        sentences = [line.strip() for line in f if line.strip()]
    collection = get_collection()
    rows = []
    for i, sentence in enumerate(sentences, 1):
        for mode in ("rag", "no_rag"):
            rules = retrieve(collection, sentence) if mode == "rag" else []
            try:
                parsed, _raw, latency = tutor_turn([], sentence, LEVEL, rules, "English")
            except Exception as e:
                print(f"[{i}/{len(sentences)}] {mode}: error {e}")
                continue
            rows.append({
                "id": i,
                "sentence": sentence,
                "mode": mode,
                "corrected": parsed["corrected"] or "",
                "error_categories": ";".join(e["category"] for e in parsed["errors"]),
                "rules_retrieved": ";".join(r["id"] for r in rules),
                "grounded": parsed["grounded"],
                "latency_s": round(latency, 2),
                "reply": parsed["reply"],
                "explanation_correct": "",
                "notes": "",
            })
            print(f"[{i}/{len(sentences)}] {mode} done")
    with open(RESULTS_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nSaved {len(rows)} rows to {RESULTS_FILE}. Now rate the column 'explanation_correct'.")


def summarize(path):
    stats = defaultdict(lambda: {"n": 0, "correct": 0, "grounded": 0, "latency": 0.0})
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            rating = row["explanation_correct"].strip()
            if rating not in ("0", "1"):
                continue  # skip rows not rated
            s = stats[row["mode"]]
            s["n"] += 1
            s["correct"] += int(rating)
            s["grounded"] += row["grounded"].strip().lower() == "true"
            s["latency"] += float(row["latency_s"] or 0)
    if not stats:
        print("No rated rows found. Fill 'explanation_correct' with 0 or 1.")
        return
    print(f"{'mode':8} {'rated':>6} {'correct':>9} {'incorrect':>10} {'grounded':>9} {'avg latency':>12}")
    for mode, s in stats.items():
        wrong = s["n"] - s["correct"]
        print(f"{mode:8} {s['n']:>6} {s['correct'] / s['n']:>9.0%} {wrong / s['n']:>10.0%} "
              f"{s['grounded'] / s['n']:>9.0%} {s['latency'] / s['n']:>10.1f} s")
    print("\nReport these numbers as they are, even if the difference between modes is small.")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "run":
        run()
    elif len(sys.argv) >= 3 and sys.argv[1] == "summarize":
        summarize(sys.argv[2])
    else:
        print(__doc__)
