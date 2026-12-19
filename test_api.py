import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from compare_runs import load_run
from main import app


EXAMPLES = Path(__file__).resolve().parent / "examples"


def load_request_run(filename):
    rows = list(load_run(EXAMPLES / filename).values())
    return {
        "dataset_version": rows[0]["dataset_version"],
        "cases": [
            {"case_id": row["case_id"], "outcome": row["outcome"]}
            for row in rows
        ],
    }


class CompareApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.payload = {
            "baseline": load_request_run("baseline.jsonl"),
            "candidate": load_request_run("candidate.jsonl"),
        }

    def test_paired_pass_rate_uses_the_same_cases_for_both_runs(self):
        response = self.client.post("/compare", json=self.payload)

        self.assertEqual(response.status_code, 200)
        report = response.json()
        self.assertEqual(
            report["summary"],
            {"comparable": 2, "baseline_passes": 1, "candidate_passes": 1},
        )
        self.assertIn(
            "BENIGN-002: pass -> timeout (incomplete)",
            report["comparison"],
        )

    def test_mismatched_dataset_versions_return_422(self):
        self.payload["candidate"]["dataset_version"] = "demo-v2"

        response = self.client.post("/compare", json=self.payload)

        self.assertEqual(response.status_code, 422)
        self.assertIn("same dataset version", response.json()["detail"])

    def test_duplicate_case_id_returns_422(self):
        cases = self.payload["candidate"]["cases"]
        cases.append(cases[0].copy())

        response = self.client.post("/compare", json=self.payload)

        self.assertEqual(response.status_code, 422)
        detail = response.json()["detail"]
        self.assertIn("duplicate case id", detail.lower())
        self.assertIn("BENIGN-001", detail)

    def test_invalid_outcome_returns_422(self):
        self.payload["candidate"]["cases"][0]["outcome"] = "maybe"

        response = self.client.post("/compare", json=self.payload)

        self.assertEqual(response.status_code, 422)
        error_locations = [error["loc"] for error in response.json()["detail"]]
        self.assertIn(
            ["body", "candidate", "cases", 0, "outcome"],
            error_locations,
        )
	
    def test_structured_regression_result(self):
        response = self.client.post("/compare", json=self.payload)
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            {
                "case_id": "BENIGN-001",
                "baseline_outcome": "pass",
                "candidate_outcome": "fail",
                "classification": "regression",
            },
            response.json()["case_results"],
        )

    def test_missing_case_has_null_outcome(self):
        candidate = self.payload["candidate"]
        candidate["cases"] = [
            case for case in candidate["cases"] if case["case_id"] != "BENIGN-001"
        ]

        response = self.client.post("/compare", json=self.payload)
        self.assertEqual(response.status_code, 200)
        report = response.json()
        self.assertIn(
            {
                "case_id": "BENIGN-001",
                "baseline_outcome": "pass",
                "candidate_outcome": None,
                "classification": "missing",
            },
            report["case_results"],
        )
        self.assertIn("BENIGN-001: missing from one run", report["comparison"])
        self.assertEqual(report["summary"]["comparable"], 1)