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


def compare_runs(baseline, candidate):
    comparisons = []
    for case_id in sorted(baseline.keys() | candidate.keys()):
        if case_id not in baseline or case_id not in candidate:
            comparisons.append(f"{case_id}: missing from one run")
            continue
        before = baseline[case_id]["outcome"]
        after = candidate[case_id]["outcome"]
        comparisons.append(f"{case_id}: {before} -> {after} ({classify(before, after)})")
    return comparisons


def main():
    examples = Path(__file__).resolve().parent / "examples"
    baseline = load_run(examples / "baseline.jsonl")
    candidate = load_run(examples / "candidate.jsonl")
    for result in compare_runs(baseline, candidate):
        print(result)


if __name__ == "__main__":
    main()