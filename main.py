from typing import Annotated, Literal
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints

from compare_runs import compare_case_results, format_comparisons, summarize_runs


app = FastAPI(title="guardrail-release-comparator")

class CaseResult(BaseModel):
	case_id:  str
	outcome: Literal["pass","fail","timeout"]

class RunSummary(BaseModel):
	comparable: int
	baseline_passes: int
	candidate_passes: int


class EvaluationRun(BaseModel):
	dataset_version: str
	cases: list[CaseResult]


class CompareRequest(BaseModel):
	baseline: EvaluationRun
	candidate: EvaluationRun

class CaseComparison(BaseModel):
    case_id: str
    baseline_outcome: Literal["pass", "fail", "timeout"] | None
    candidate_outcome: Literal["pass", "fail", "timeout"] | None
    classification: Literal[
        "regression", "improvement", "incomplete", "unchanged", "missing"
    ]


class CompareResponse(BaseModel):
    comparison: list[str]
    summary: RunSummary
    case_results: list[CaseComparison]





def index_cases(run: EvaluationRun) -> dict[str, dict[str, str]]:
	cases = {}
	for case in run.cases:
		if case.case_id in cases:
			raise HTTPException(
				status_code=422,
				detail=f"duplicate case id : {case.case_id}",
			)
		cases[case.case_id] = {"outcome": case.outcome}
	return cases



@app.post("/compare", response_model=CompareResponse)
def compare(request: CompareRequest):
    if request.baseline.dataset_version != request.candidate.dataset_version:
        raise HTTPException(
            status_code=422,
            detail="Baseline and candidate must use the same dataset version",
        )

    baseline = index_cases(request.baseline)
    candidate = index_cases(request.candidate)
    case_results = compare_case_results(baseline, candidate)

    return {
        "comparison": format_comparisons(case_results),
        "summary": summarize_runs(baseline, candidate),
        "case_results": case_results,
    }

MODEL_ID = "intfloat/multilingual-e5-small"
ReplyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

class ReplyPair(BaseModel):
	reply_a: ReplyText
	reply_b: ReplyText

@lru_cache(maxsize=1)
def get_embedding_model():
	from sentence_transformers import SentenceTransformer
	return SentenceTransformer(MODEL_ID, device="cpu")


@app.post("/compare-replies")
def compare_replies(pair: ReplyPair):
	model = get_embedding_model()
	texts = [f"query: {pair.reply_a}", f"query: {pair.reply_b}"]
	
	tokens = model.tokenizer(texts, truncation=False, verbose=False)["input_ids"]
	if any(len(ids) > model.max_seq_length for ids in tokens):
		raise HTTPException(
			status_code=442,
			detail = f"each reply must fir within {model.max_seq_length} model tokens.",
		)
	vectors = model.encode(texts, normalize_embeddings=True)
	score = float(vectors[0] @ vectors[1])
	
	return {
		"model": MODEL_ID,
		"exact match": pair.reply_a == pair.reply_b,
		"cosine similarity": round(max(-1.0, min(1.0, score)), 4),
	}

 
		
