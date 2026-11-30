"""Independent CSV-to-HTTP forecast audit; creates one admitted comparison run.

Temporarily withholds ONLY that new run's CSV to exercise the legacy preview,
then restores the exact bytes. No archived evidence is changed.
"""
import csv
import json
import math
import os
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get("AAT_URL", "http://localhost:8081")
WEEKS = [("2024-03-01", "2024-03-08"), ("2024-03-08", "2024-03-15"),
         ("2024-03-15", "2024-03-22"), ("2024-03-22", "2024-03-29"), ("2024-03-29", "2024-04-01")]


def request(path, expected=200, body=None):
    req = Request(BASE + path, data=json.dumps(body).encode() if body else None,
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=150) as response:
            assert response.status == expected
            return json.load(response)
    except HTTPError as error:
        assert error.code == expected, (path, error.code, error.read().decode())


def forecast(path, model, start, end, expected=200):
    return request(path + "?" + urlencode(dict(model=model, start=start, endExclusive=end)), expected)


def verify(path, directory):
    summary = json.loads((directory / "summary.json").read_text())
    rows = list(csv.DictReader((directory / "predictions.csv").open()))
    checked = 0
    examples = []
    for model in summary["selection"]:
        for start, end in WEEKS:
            actual = forecast(path, model, start, end)
            expected = [r for r in rows if r["fold"] == "March" and r["model"] == model and start <= r["timestamp"] < end]
            assert actual["model"] == model and actual["units"] == "kW"
            assert actual["evidence"] == "prediction-export"
            assert "Timezone-naive" in actual["timestampConvention"]
            assert len(actual["points"]) == len(expected)
            assert actual["missingHours"] == actual["expectedHours"] - len(expected)
            assert all(c["rows"] == 722 for c in actual["coverage"])
            for exported, point in zip(expected, actual["points"]):
                assert point["timestamp"] == exported["timestamp"]
                assert point["actual"] == float(exported["actual"]) and point["predicted"] == float(exported["predicted"])
                residual = Decimal(exported["actual"]) - Decimal(exported["predicted"])
                assert math.isclose(point["residual"], float(residual), abs_tol=1e-10, rel_tol=1e-12)
                assert math.isclose(point["absoluteError"], float(abs(residual)), abs_tol=1e-10, rel_tol=1e-12)
                checked += 1
            if model == summary["selected"]:
                for i in sorted({0, len(expected) // 2, len(expected) - 1}):
                    if expected:
                        examples.append(dict(model=model, **actual["points"][i]))
    return dict(rowsChecked=checked, examples=examples)


def main():
    receipts = {"reference": verify("/api/reference/forecast", ROOT / "evidence")}
    ident = str(uuid4())
    run = request("/api/runs", 201, dict(id=ident, mode="compare", start="2024-01-01", endExclusive="2024-04-01"))
    assert run["state"] == "COMPLETED"
    directory = ROOT / "runs" / ident
    path = f"/api/runs/{ident}/forecast"
    receipts["run"] = dict(id=ident, **verify(path, directory))
    default = request(path + "?" + urlencode(dict(start=WEEKS[0][0], endExclusive=WEEKS[0][1])))
    assert default["model"] == run["result"]["selected"]
    for model, start, end in [("missing model", *WEEKS[0]), ("Tree / calendar", "2024-02-29", "2024-03-02"),
                              ("Tree / calendar", "2024-03-29", "2024-04-02"), ("Tree / calendar", "2024-03-01", "2024-03-09"),
                              ("Tree / calendar", "2024-03-08", "2024-03-01"), ("Tree / calendar", "2024-03-01", "2024-03-01"),
                              ("Tree / calendar", "2024-03-32", "2024-04-01")]:
        forecast(path, model, start, end, 400)
    request(path, 400)
    forecast(f"/api/runs/{uuid4()}/forecast", "Persistence", *WEEKS[0], 404)
    csv_file = directory / "predictions.csv"
    held = directory / "predictions.csv.audit-held"
    assert not held.exists()
    csv_file.rename(held)
    try:
        preview = forecast(path, run["result"]["selected"], *WEEKS[0])
        assert preview["evidence"] == "summary-preview" and len(preview["points"]) == 48
        assert preview["missingHours"] == 120
        for p, stored in zip(preview["points"], run["result"]["trace"]):
            assert all(p[k] == stored[k] for k in ("timestamp", "actual", "predicted"))
            assert math.isclose(p["residual"], stored["actual"] - stored["predicted"], abs_tol=1e-12)
        assert not forecast(path, "Persistence", *WEEKS[0])["points"]
        assert not forecast(path, run["result"]["selected"], *WEEKS[1])["points"]
        receipts["legacy"] = dict(simulated=True, method="Temporarily withheld new run CSV; restored in finally", preview=preview)
    finally:
        held.rename(csv_file)
    original = csv_file.read_bytes()
    try:
        # A malformed stored clock must fail explicitly, without silently using a preview.
        csv_file.write_bytes(original.replace(b"2024-03-01 00:00:00,March", b"2024-03-32 00:00:00,March", 1))
        forecast(path, "Persistence", *WEEKS[0], 409)
    finally:
        csv_file.write_bytes(original)
    forecast(path, "Persistence", *WEEKS[0])
    out = ROOT / "audit_forecast_20261130"
    out.mkdir(exist_ok=True)
    (out / "forecast_receipt.json").write_text(json.dumps(receipts, indent=2))
    print(f"PASS reference + new compare {ident}: {receipts['reference']['rowsChecked'] + receipts['run']['rowsChecked']} raw March rows, signed/absolute errors, 5 slices × 8 models each; invalid model/dates/span/clock, missing run and exact legacy preview")


if __name__ == "__main__":
    main()
