"""WP7 - statistics for the pilot study, computed ONLY from your real data files.

Fill the three CSV templates of this folder with real answers, then run from the project folder:

    python pilot/analyze_pilot.py

Files (UTF-8 CSV, decimal point or comma accepted):
  pilot_scores.csv : participant_id,group,pre_score,post_score        group = intervention | comparison
  tam.csv          : participant_id,pu1,pu2,peou1,peou2,bi1           Likert 1-5 (intervention group only)
  affective.csv    : participant_id,group,anx_pre,anx_post,wtc_pre,wtc_post,conf_pre,conf_post   Likert 1-5

Never invent or fill in values. With a very small sample, report the numbers as they are and say
clearly that the sample is small; the Mann-Whitney / Wilcoxon results are shown as a robustness check.
"""
import csv
import os
import statistics as st
import sys

try:
    from scipy import stats
except ImportError:
    raise SystemExit("scipy is required: pip install scipy")

HERE = os.path.dirname(os.path.abspath(__file__))


def read(name):
    path = os.path.join(HERE, name)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]


def num(x):
    return float(str(x).strip().replace(",", "."))


def mean_sd(v):
    return (st.mean(v), st.stdev(v)) if len(v) > 1 else (v[0], float("nan")) if v else (float("nan"),) * 2


def cohen_d(a, b):
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    sp = (((len(a) - 1) * st.variance(a) + (len(b) - 1) * st.variance(b)) / (len(a) + len(b) - 2)) ** 0.5
    return (st.mean(a) - st.mean(b)) / sp if sp else float("nan")


def paired(pre, post, label):
    if len(pre) < 2:
        print(f"  {label}: not enough data (n={len(pre)})")
        return
    t, p = stats.ttest_rel(post, pre)
    try:
        w = stats.wilcoxon(post, pre).pvalue
    except ValueError:
        w = float("nan")
    m1, s1 = mean_sd(pre)
    m2, s2 = mean_sd(post)
    print(f"  {label}: n={len(pre)}  pre {m1:.2f} (SD {s1:.2f})  post {m2:.2f} (SD {s2:.2f})  "
          f"paired t={t:.2f}, p={p:.4f}  [Wilcoxon p={w:.4f}]")


def main():
    scores = read("pilot_scores.csv")
    print("\n=== Table 4.7/4.8 - Proficiency gain (post - pre) ===")
    if scores:
        gains = {}
        for r in scores:
            gains.setdefault(r["group"].strip().lower(), []).append(num(r["post_score"]) - num(r["pre_score"]))
        for g, v in gains.items():
            m, s = mean_sd(v)
            print(f"  {g}: n={len(v)}  mean gain {m:.2f} (SD {s:.2f})")
        a, b = gains.get("intervention", []), gains.get("comparison", [])
        if len(a) > 1 and len(b) > 1:
            t, p = stats.ttest_ind(a, b, equal_var=False)
            u = stats.mannwhitneyu(a, b, alternative="two-sided").pvalue
            print(f"  Welch t-test intervention vs comparison: t={t:.2f}, p={p:.4f}, Cohen's d={cohen_d(a, b):.2f}"
                  f"  [Mann-Whitney p={u:.4f}]")
        else:
            print("  Need at least 2 participants in each group for the group comparison.")
    else:
        print("  pilot_scores.csv is empty.")

    tam = read("tam.csv")
    print("\n=== Table 4.7/4.8 - Technology acceptance (Likert 1-5, neutral midpoint = 3) ===")
    if tam:
        constructs = {"Perceived usefulness": ("pu1", "pu2"), "Perceived ease of use": ("peou1", "peou2"),
                      "Intention to continue": ("bi1",)}
        for name, cols in constructs.items():
            v = [st.mean(num(r[c]) for c in cols) for r in tam]
            m, s = mean_sd(v)
            if len(v) > 1:
                t, p = stats.ttest_1samp(v, 3.0)
                try:
                    w = stats.wilcoxon([x - 3.0 for x in v]).pvalue
                except ValueError:
                    w = float("nan")
                print(f"  {name}: n={len(v)}  mean {m:.2f} (SD {s:.2f})  one-sample t vs 3: t={t:.2f}, "
                      f"p={p:.4f}  [Wilcoxon p={w:.4f}]")
            else:
                print(f"  {name}: n={len(v)}  mean {m:.2f}")
    else:
        print("  tam.csv is empty.")

    aff = read("affective.csv")
    print("\n=== Table 4.9 - Speaking anxiety, willingness to communicate, confidence ===")
    if aff:
        for key, label in (("anx", "Speaking anxiety"), ("wtc", "Willingness to communicate"),
                           ("conf", "Self-perceived competence")):
            for g in sorted({r["group"].strip().lower() for r in aff}):
                rows = [r for r in aff if r["group"].strip().lower() == g]
                paired([num(r[f"{key}_pre"]) for r in rows], [num(r[f"{key}_post"]) for r in rows],
                       f"{label} ({g})")
    else:
        print("  affective.csv is empty.")
    print("\nReminder: report the sample sizes, say that the pilot is small and short, and do not claim more "
          "than the numbers show.")


if __name__ == "__main__":
    sys.exit(main())
