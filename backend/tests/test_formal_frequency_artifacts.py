import json
from collections import Counter
from pathlib import Path

import pytest


RUNS = Path(__file__).resolve().parents[2] / "data" / "experiments" / "overlapping-community-detection"
MANIFEST = RUNS / "formal-runs" / "manifest.json"
SKIP_REASON = "本機尚未產生正式頻率實驗產物；先執行 backend/experiments/run_formal_experiments.py。"
CASES = (json.loads(MANIFEST.read_text(encoding="utf-8"))["cases"]
         if MANIFEST.exists() else [])


def _read(path):
    return json.loads((RUNS / path).read_text(encoding="utf-8"))


@pytest.mark.skipif(not CASES, reason=SKIP_REASON)
@pytest.mark.parametrize("case", CASES, ids=lambda case: case["name"])
def test_balanced_frequency_matches_pairs_used_by_e4_and_e5(case):
    inputs = dict(zip(case["frequency_scenarios"], case["event_files"], strict=True))
    events = _read(inputs["balanced"])["events"]
    runs = [_read(path) for path in case["records"]]
    e4, e5 = (next(run for run in runs if run["config"]["mode"] == mode
                   and run["config"]["events"] == events) for mode in ("E4", "E5"))
    result = e4["results"][0]
    assert result["status"] == "complete"
    frequencies = {
        tuple(row["people"]): item["frequency"] for row in result["results"]
        for item in row["types"] if item["type"] == "R3" and item["status"] == "established"
    }
    event_counts = Counter(tuple(sorted(event["people"])) for event in events)
    assert all(event["primary_type"] == "R3" for event in events)
    assert frequencies == event_counts
    groups = [set(group) for group in case["expected_communities"]]
    within, cross = set(), set()
    for pair, count in frequencies.items():
        (within if any(set(pair) <= group for group in groups) else cross).add(count)
    assert within == cross == {2}
    assert e5["e4_results"] == e4["results"]

    report = next(item for item in _read("formal-runs/formal-report.json")["cases"]
                  if item["name"] == case["name"])
    balanced_records = [row for row in report["records"] if row["frequency_scenario"] == "balanced"]
    assert {row["run_id"] for row in balanced_records} == {e4["id"], e5["id"]}
    assert all(_read("formal-runs/" + row["replay_audit"])["passed"] for row in balanced_records)
