"""Re-run only the (sentence, mode) pairs that are missing from results.csv and append them.

Run from the project folder, in the same window where the LLM_* variables were set:
    python rerun_missing.py
"""
import csv
import time

from evaluate import LEVEL, RESULTS_FILE, SENTENCES_FILE
from tutor import get_collection, retrieve, tutor_turn

with open(SENTENCES_FILE, encoding="utf-8") as f:
    sentences = [line.strip() for line in f if line.strip()]

with open(RESULTS_FILE, encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    done = {(int(r["id"]), r["mode"]) for r in reader}

missing = [(i, m) for i in range(1, len(sentences) + 1) for m in ("rag", "no_rag") if (i, m) not in done]
print("Missing:", missing)
if not missing:
    raise SystemExit("Nothing to do: results.csv is complete.")

collection = get_collection()
new_rows = []
for i, mode in missing:
    sentence = sentences[i - 1]
    rules = retrieve(collection, sentence) if mode == "rag" else []
    for attempt in range(1, 4):
        try:
            parsed, _raw, latency = tutor_turn([], sentence, LEVEL, rules, "English")
            break
        except Exception as e:
            print(f"[{i}/{len(sentences)}] {mode}: attempt {attempt} failed: {str(e)[:150]}")
            parsed = None
            time.sleep(30)
    if parsed is None:
        print(f"[{i}/{len(sentences)}] {mode}: still failing, leave it out.")
        continue
    new_rows.append({
        "id": i, "sentence": sentence, "mode": mode,
        "corrected": parsed["corrected"] or "",
        "error_categories": ";".join(e["category"] for e in parsed["errors"]),
        "rules_retrieved": ";".join(r["id"] for r in rules),
        "grounded": parsed["grounded"], "latency_s": round(latency, 2),
        "reply": parsed["reply"], "explanation_correct": "", "notes": "",
    })
    print(f"[{i}/{len(sentences)}] {mode} done")

with open(RESULTS_FILE, "a", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writerows(new_rows)
print(f"Appended {len(new_rows)} row(s) to {RESULTS_FILE}.")
