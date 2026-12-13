"""Evaluate Agent 1 on the sample programs.

Usage:
    python evaluate.py            # run all samples (resumes if interrupted)
    python evaluate.py --fresh    # ignore saved results and start again
    python evaluate.py L01 L04    # run only samples whose name starts with these
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(BASE, "samples")
OUTPUTS = os.path.join(BASE, "outputs")
TRUTH_FILE = os.path.join(SAMPLES, "logic_ground_truth.json")
CACHE_FILE = os.path.join(OUTPUTS, "eval_results.json")
REPORT_FILE = os.path.join(OUTPUTS, "evaluation_report.json")

LINE_TOLERANCE = 1   # a finding counts if the true line is within +-1 of its range
CATEGORIES = ["syntax", "runtime", "logic"]


def matches(finding: dict, bug: dict) -> bool:
    """Same category and the true line falls inside the finding's lines (+-1)."""
    if finding.get("category") != bug["category"]:
        return False
    start = finding.get("line_start", 0) - LINE_TOLERANCE
    end = finding.get("line_end", 0) + LINE_TOLERANCE
    return start <= bug["line"] <= end


def score_sample(findings: list, true_bugs: list) -> dict:
    """Return TP / FP / FN counts per category for one sample."""
    counts = {c: {"tp": 0, "fp": 0, "fn": 0} for c in CATEGORIES + ["other"]}
    unmatched_bugs = list(true_bugs)

    for finding in findings:
        hit = next((b for b in unmatched_bugs if matches(finding, b)), None)
        category = finding.get("category")
        key = category if category in CATEGORIES else "other"
        if hit:
            unmatched_bugs.remove(hit)
            counts[key]["tp"] += 1
        else:
            counts[key]["fp"] += 1

    for bug in unmatched_bugs:
        counts[bug["category"]]["fn"] += 1

    return counts


def prf(tp: int, fp: int, fn: int) -> tuple:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return precision, recall, f1


def combine(all_counts: list) -> dict:
    total = {c: {"tp": 0, "fp": 0, "fn": 0} for c in CATEGORIES + ["other"]}
    for counts in all_counts:
        for cat, values in counts.items():
            for k in ("tp", "fp", "fn"):
                total[cat][k] += values[k]
    return total


def print_table(total: dict):
    print("\n" + "=" * 62)
    print(f"{'Error type':<14}{'TP':>4}{'FP':>4}{'FN':>4}{'Precision':>11}{'Recall':>9}{'F1':>8}")
    print("-" * 62)
    for cat in CATEGORIES:
        v = total[cat]
        p, r, f = prf(v["tp"], v["fp"], v["fn"])
        print(f"{cat:<14}{v['tp']:>4}{v['fp']:>4}{v['fn']:>4}{p:>11.2f}{r:>9.2f}{f:>8.2f}")

    tp = sum(total[c]["tp"] for c in total)
    fp = sum(total[c]["fp"] for c in total)
    fn = sum(total[c]["fn"] for c in total)
    p, r, f = prf(tp, fp, fn)
    print("-" * 62)
    print(f"{'OVERALL':<14}{tp:>4}{fp:>4}{fn:>4}{p:>11.2f}{r:>9.2f}{f:>8.2f}")
    if total["other"]["fp"]:
        print(f"(includes {total['other']['fp']} false positives in other categories, "
              "e.g. security/error_handling)")
    print("=" * 62)


def main():
    from crew import run_analysis   # imported here so scoring can be tested alone

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    fresh = "--fresh" in sys.argv

    os.makedirs(OUTPUTS, exist_ok=True)
    with open(TRUTH_FILE, encoding="utf-8") as f:
        truth = json.load(f)

    cache = {}
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, encoding="utf-8") as f:
            cache = json.load(f)

    names = [n for n in truth if not args or any(n.startswith(a) for a in args)]

    for i, name in enumerate(names, 1):
        if name in cache and not cache[name].get("failed") and not fresh:
            print(f"[{i}/{len(names)}] {name}: using saved result")
            continue

        print(f"[{i}/{len(names)}] {name}: running agent...")
        try:
            result = run_analysis(os.path.join(SAMPLES, name), truth[name]["intent"], explain=False)
            cache[name] = {
                "findings": result["findings"],
                "parse_error": result["parse_error"],
                "failed": bool(result["parse_error"]),
            }
        except Exception as e:
            cache[name] = {"findings": [], "parse_error": str(e), "failed": True}
            print(f"    failed: {e}")

        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2)

    # ---- score ----
    all_counts = []
    print("\nPer-sample results:")
    for name in names:
        entry = cache.get(name, {"findings": [], "failed": True})
        counts = score_sample(entry["findings"], truth[name]["bugs"])
        all_counts.append(counts)

        tp = sum(v["tp"] for v in counts.values())
        fp = sum(v["fp"] for v in counts.values())
        fn = sum(v["fn"] for v in counts.values())
        note = "  (agent output invalid)" if entry.get("failed") else ""
        print(f"  {name:<20} TP={tp} FP={fp} FN={fn}{note}")

    total = combine(all_counts)
    print_table(total)

    report = {
        "samples": names,
        "totals": total,
        "metrics": {
            cat: dict(zip(("precision", "recall", "f1"),
                          prf(total[cat]["tp"], total[cat]["fp"], total[cat]["fn"])))
            for cat in CATEGORIES
        },
    }
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\nSaved: {REPORT_FILE}")


if __name__ == "__main__":
    main()