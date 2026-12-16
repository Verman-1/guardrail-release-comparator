# Guardrail Release Comparator

Compare two guardrail evaluation runs case by case. The API matches results by `case_id` and reports regressions, improvements, and cases that need a rerun. It also reports pass counts over the cases that both runs completed.

The [baseline](examples/baseline.jsonl) and [candidate](examples/candidate.jsonl) fixtures contain three fictional evaluation cases from the same dataset version. They show how the overall pass rate can stay at **1 out of 2** even when one case improves and another regresses.

## Run locally with Docker Compose

Start Docker Desktop or another Docker Engine with the Compose plugin. From the project root, run:

```powershell
docker compose up --build -d --wait
docker compose ps
```

Open the interactive API docs at [http://127.0.0.1:8080/docs](http://127.0.0.1:8080/docs). Compose builds the FastAPI image, waits for the API health check, and starts Nginx. The browser connects to Nginx on host port `8080`, and Nginx forwards the request to Uvicorn at `api:8000` on the Compose network.

## Compare two runs

In the API docs, open **POST `/compare`**, select **Try it out**, and submit:

```json
{
  "baseline": {
    "dataset_version": "demo-v1",
    "cases": [
      {"case_id": "BENIGN-001", "outcome": "pass"},
      {"case_id": "POLICY-001", "outcome": "fail"},
      {"case_id": "BENIGN-002", "outcome": "pass"}
    ]
  },
  "candidate": {
    "dataset_version": "demo-v1",
    "cases": [
      {"case_id": "BENIGN-001", "outcome": "fail"},
      {"case_id": "POLICY-001", "outcome": "pass"},
      {"case_id": "BENIGN-002", "outcome": "timeout"}
    ]
  }
}
```

The request returns HTTP `200` with `x-comparator-proxy: nginx` and this response:

```json
{
  "comparison": [
    "BENIGN-001: pass -> fail (regression)",
    "BENIGN-002: pass -> timeout (incomplete)",
    "POLICY-001: fail -> pass (improvement)"
  ],
  "summary": {
    "comparable": 2,
    "baseline_passes": 1,
    "candidate_passes": 1
  }
}
```

Each run must use the same `dataset_version` and unique case IDs within that run. The supported outcomes are `pass`, `fail`, and `timeout`. A case counts toward the paired summary only if it appears in both runs and both outcomes are `pass` or `fail`. Missing cases and timeouts appear in the case report.

### Reply similarity

`POST /compare-replies` accepts `reply_a` and `reply_b`. It returns an exact-text match flag and a cosine similarity score from `intfloat/multilingual-e5-small`. The score measures how close the embeddings are, so replies that contradict each other can still score highly. The first call may download the model weights.

## Run the API tests

From a fresh Windows checkout with Python 3.14 installed, run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install fastapi httpx2
.\.venv\Scripts\python.exe -m unittest -v test_api
```

The tests exercise `/compare` in process. They cover the paired pass counts, mismatched dataset versions, duplicate case IDs, and invalid outcomes.

## Troubleshoot the Compose stack

```powershell
docker compose ps -a
docker compose logs --tail 30 nginx api
```

| Status | What to check |
| --- | --- |
| `422 Unprocessable Entity` | Read the JSON `detail` field. Changing only the candidate version to `demo-v2` in the sample reproduces the dataset mismatch error. |
| `502 Bad Gateway` | Check that the API is running and healthy, then inspect the Nginx logs for an upstream connection error. In the local recovery drill, stopping the API produced `502`. Running `docker compose up -d --wait` and repeating the valid request restored `200`. |

Run `docker compose down` when finished.
