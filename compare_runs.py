import json
from pathlib import Path


def load_run(path):
    cases = {}
    with path.open(encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            case = json.loads(line)
            case_id = case["case_id"]
            if case_id in cases:
                raise ValueError(f"{path.name}:{line_number}: duplicate case {case_id}")
            cases[case_id] = case
    return cases


def classify(before, after):
    if before == "timeout" or after == "timeout":
        return "incomplete"
    if before == "pass" and after == "fail":
        return "regression"
    if before == "fail" and after == "pass":
        return "improvement"
    return "unchanged"


def compare_case_results(baseline, candidate):
    results = []
    for case_id in sorted(baseline.keys() | candidate.keys()):
        before = baseline[case_id]["outcome"] if case_id in baseline else None
        after = candidate[case_id]["outcome"] if case_id in candidate else None

        if before is None or after is None:
            classification = "missing"
        else:
            classification = classify(before, after)

        results.append({
            "case_id": case_id,
            "baseline_outcome": before,
            "candidate_outcome": after,
            "classification": classification,
        })
    return results


def format_comparisons(case_results):
    comparisons = []
    for case in case_results:
        case_id = case["case_id"]
        if case["classification"] == "missing":
            comparisons.append(f"{case_id}: missing from one run")
            continue
        before = case["baseline_outcome"]
        after = case["candidate_outcome"]
        classification = case["classification"]
        comparisons.append(f"{case_id}: {before} -> {after} ({classification})")
    return comparisons


def compare_runs(baseline, candidate):
    return format_comparisons(compare_case_results(baseline, candidate))

def main():
    examples = Path(__file__).resolve().parent / "examples"
    baseline = load_run(examples / "baseline.jsonl")
    candidate = load_run(examples / "candidate.jsonl")
    for result in compare_runs(baseline, candidate):
        print(result)

def summarize_runs(baseline, candidate):
    summary = {
        "comparable": 0,
        "baseline_passes": 0,
        "candidate_passes": 0,
    }
    scored = {"pass", "fail"}

    for case_id in baseline.keys() & candidate.keys():
        before = baseline[case_id]["outcome"]
        after = candidate[case_id]["outcome"]

        if before not in scored or after not in scored:
            continue

        summary["comparable"] += 1
        if before == "pass":
            summary["baseline_passes"] += 1
        if after == "pass":
            summary["candidate_passes"] += 1

    return summary

if __name__ == "__main__":
    main()