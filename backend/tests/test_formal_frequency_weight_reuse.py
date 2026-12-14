"""Reuse the two published formal frequency scenarios across weight changes."""
import json
from collections import Counter
from pathlib import Path
from shutil import copyfile

import pytest
from fastapi.testclient import TestClient

from app.http import routes
from app.main import app

ROOT = Path(__file__).resolve().parents[2] / "data" / "experiments" / "overlapping-community-detection"
MANIFEST = ROOT / "formal-runs" / "manifest.json"
CASES = (json.loads(MANIFEST.read_text(encoding="utf-8"))["cases"]
         if MANIFEST.exists() else [])
SKIP = "本機尚未產生正式頻率實驗產物；先執行 backend/experiments/run_formal_experiments.py。"


def _read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def _frequencies(experiment):
    return {tuple(row["people"]): item["frequency"]
            for row in experiment["results"][0]["results"]
            for item in row["types"] if item["type"] == "R3" and item["status"] == "established"}


def _within_cross(case, frequencies):
    groups = [set(group) for group in case["expected_communities"]]
    within, cross = set(), set()
    for pair, count in frequencies.items():
        (within if any(set(pair) <= group for group in groups) else cross).add(count)
    return within, cross


@pytest.mark.skipif(not CASES, reason=SKIP)
@pytest.mark.parametrize("case", CASES, ids=lambda case: case["name"])
def test_formal_scenarios_reuse_event_version_when_weights_change(tmp_path, monkeypatch, case):
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    api = TestClient(app)
    metadata = _read(f"formal-runs/inputs/{case['name']}.json")
    identifier = metadata["id"]
    copyfile(ROOT / "formal-runs" / "inputs" / f"{case['name']}.ttl",
             tmp_path / f"{identifier}.ttl")
    copyfile(ROOT / "formal-runs" / "inputs" / f"{case['name']}.json",
             tmp_path / f"{identifier}.json")
    validation = api.post(f"/api/datasets/{identifier}/validations")
    assert validation.status_code == 201, validation.text
    data_version = validation.json()["version"]
    changed = api.post("/api/relationship-weights", json={
        "weights": {"R1": 1, "R2": 4, "R3": 3, "R4": 5}})
    assert changed.status_code == 201, changed.text
    for scenario, path in zip(case["frequency_scenarios"], case["event_files"], strict=True):
        source = _read(path)
        events, period = source["events"], source["observation_period"]
        for index, event in enumerate(events):
            event.setdefault("event_id", f"{scenario}-{index}")
        published = api.post(f"/api/datasets/{identifier}/interaction-data-versions", json={
            "data_version": data_version, "event_period": period, "events": events,
            "observation_coverage": {"batch_declarations": [period]}})
        assert published.status_code == 201, published.text
        version = published.json()["id"]
        base = {"data_version": data_version, "mode": "E4", "thresholds": [0.5],
                "minimum_size": 3, "selected_types": ["R1", "R2", "R3", "R4"],
                "interaction_data_version": version,
                "start_date": period["start_date"], "end_date": period["end_date"]}
        experiments = f"/api/datasets/{identifier}/relationship-analysis/experiments"
        original = api.post(experiments, json=base)
        reweighted = api.post(experiments, json={**base, "weight_version": changed.json()["id"]})
        assert original.status_code == 201, original.text
        assert reweighted.status_code == 201, reweighted.text
        first, second = original.json(), reweighted.json()
        assert first["config"]["interaction_data_version"] == version
        assert second["config"]["interaction_data_version"] == version
        assert first["config"]["observation_period"] == second["config"]["observation_period"] == period
        frequencies = _frequencies(first)
        assert frequencies == _frequencies(second)
        assert frequencies == Counter(tuple(sorted(event["people"])) for event in events)
        within, cross = _within_cross(case, frequencies)
        if scenario == "assortative":
            assert min(within) > max(cross)
        else:
            assert within == cross == {2}
