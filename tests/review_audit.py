"""Verify the Java evidence projection against the saved results and a real run."""
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

base = os.environ.get("AAT_URL", "http://127.0.0.1:8080")
root = Path(__file__).resolve().parents[1]

def request(path, expected=200, body=None):
    payload = json.dumps(body).encode() if body is not None else None
    req = Request(base + path, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=150) as response:
            assert response.status == expected
            return json.load(response)
    except HTTPError as exc:
        assert exc.code == expected, exc
        return None

def verify(review, summary, source):
    assert review["source"] == source and review["result"] == summary
    comparison = review["comparison"]
    march = {row["model"]: row for row in summary["march"]}
    february = summary["selection"]
    picked = min(february, key=lambda name: february[name]["mae"])
    leader = min(march, key=lambda name: (march[name]["mae"], name))
    assert comparison["februarySelection"] == picked
    assert comparison["marchLeader"] == leader
    assert abs(comparison["selectionGapKw"] - (march[picked]["mae"] - march[leader]["mae"])) < 1e-9
    assert abs(comparison["selectionGainVsPersistenceKw"] - (march["Persistence"]["mae"] - march[picked]["mae"])) < 1e-9
    assert {row["name"] for row in comparison["models"]} == set(march)
    for row in comparison["models"]:
        name = row["name"]
        assert row["february"] == february[name]
        assert all(row["march"][key] == march[name][key] for key in ("mae", "rmse", "r2"))
        assert row["marchSamples"] == march[name]["n"]

verify(request("/api/reference"), json.loads((root / "evidence/summary.json").read_text()), "submission-reference")
id = str(uuid4())
body = dict(id=id, mode="history", start="2024-01-01", endExclusive="2024-04-01")
request(f"/api/runs/{id}/review", 404)
request("/api/runs", 400, dict(body, endExclusive="2024-05-01"))
run = request("/api/runs", 201, body)
assert len(run["result"]["march"]) == 5
verify(request(f"/api/runs/{id}/review"), run["result"], "completed-run")
assert request("/api/runs", 200, body) == run
request("/api/runs", 409, dict(body, mode="compare"))
print("PASS reference and completed review, selection and March ranking, exact score rows, date boundary, retry and conflicting run ID")
