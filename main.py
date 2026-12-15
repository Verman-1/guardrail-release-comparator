from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from compare_runs import compare_runs


app = FastAPI(title="guardrail-release-comparator")

class CaseResult(BaseModel):
	case_id:  str
	outcome: Literal["pass","fail","timeout"]

class EvaluationRun(BaseModel):
	dataset_version: str
	cases: list[CaseResult]


class CompareRequest(BaseModel):
	baseline: EvaluationRun
	candidate: EvaluationRun


def index_cases(run: EvaluationRun) -> dict[str, dict[str, str]]:
	cases = {}
	for case in run.cases:
		if case.case_id in cases:
			raise HTTPException(
				status_code=442,
				detail=f"duplicate case id : {case.case_id}",
			)
		cases[case.case_id] = {"outcome": case.outcome}
	return cases


@app.post("/compare")
def compare(request: CompareRequest) -> dict[str, list[str]]:
	if request.baseline.dataset_version != request.candidate.dataset_version:
		raise HTTPException(
			status=442,
			detail="Baseline and candidate must use the same dataset version",
		)

	baseline = index_cases(request.baseline)
	candidate = index_cases(request.candidate)
	return {"comparison" : compare_runs(baseline,candidate)}

