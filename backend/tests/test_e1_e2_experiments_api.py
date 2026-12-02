"""Saved E1/E2 relationship comparison runs."""
import json
from pathlib import Path
from shutil import copyfile

import pytest
from fastapi.testclient import TestClient

from app.http import routes
from app.main import app

DATASET = "/api/datasets/aecommunity"
EXPERIMENTS = DATASET + "/relationship-analysis/experiments"
BASE = "https://example.org/ae-community/"
A, B = BASE + "A", BASE + "B"


@pytest.fixture
def study(monkeypatch, tmp_path):
    fixtures = Path(__file__).parent / "fixtures"
    for name in ("aecommunity.ttl", "aecommunity.json"):
        copyfile(fixtures / name, tmp_path / name)
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    return TestClient(app)


def _version(client):
    response = client.post(DATASET + "/validations")
    assert response.status_code == 201, response.text
    return response.json()["version"]


def _pair(result):
    return next(row for row in result["results"] if row["people"] == [A, B])


def test_e1_runs_each_single_type_with_unit_distance(study):
    version = _version(study)
    response = study.post(EXPERIMENTS, json={
        "data_version": version, "mode": "E1", "thresholds": [0.5],
    })
    assert response.status_code == 201, response.text
    run = response.json()
    assert run["config"]["mode"] == "E1"
    assert run["config"]["thresholds"] == [1.0]
    assert run["config"]["selected_types"] == ["R1", "R2", "R3", "R4"]
    assert [item["experiment_type"] for item in run["results"]] == ["R1", "R2", "R3", "R4"]
    for item in run["results"]:
        assert item["threshold"] == 1
        if _pair(item)["status"] == "calculated":
            assert _pair(item)["distance"] == 1
            assert item["distance_mode"] == "single_type_unit"
        assert item["retained_edge_count"] == sum(
            row["status"] == "calculated" for row in item["results"])


def test_e2_equal_type_distance_differs_from_weighted_e3_and_replays(study):
    version = _version(study)
    profile = study.post("/api/relationship-weights", json={
        "weights": {"R1": 1, "R2": 2, "R3": 3, "R4": 5},
    })
    assert profile.status_code == 201, profile.text
    common = {"data_version": version, "weight_version": profile.json()["id"],
              "thresholds": [0.5]}
    e2 = study.post(EXPERIMENTS, json={**common, "mode": "E2"})
    e3 = study.post(EXPERIMENTS, json={**common, "mode": "E3"})
    assert e2.status_code == 201, e2.text
    assert e3.status_code == 201, e3.text
    equal_distance, weighted_distance = _pair(e2.json()["results"][0]), _pair(e3.json()["results"][0])
    assert equal_distance["distance"] == pytest.approx(1 / 2)
    assert weighted_distance["distance"] == pytest.approx(1 / 3)
    assert e2.json()["config"]["distance_mode"] == "reciprocal_established_type_count"
    assert e2.json()["input_basis"]["selected_types"] == ["R1", "R2", "R3", "R4"]
    fetched = study.get(f"{EXPERIMENTS}/{e2.json()['id']}")
    replay = study.post(f"{EXPERIMENTS}/{e2.json()['id']}/replay")
    assert fetched.status_code == 200 and fetched.json() == e2.json()
    assert replay.status_code == 201, replay.text
    assert replay.json()["config"] == e2.json()["config"]
    assert replay.json()["results"] == e2.json()["results"]


def test_e2_can_record_a_complete_narrowed_type_scope(study, tmp_path):
    metadata_path = tmp_path / "aecommunity.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata["generation_status"]["friends"] = "unknown"
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
    version = _version(study)
    response = study.post(EXPERIMENTS, json={
        "data_version": version, "mode": "E2", "selected_types": ["R1", "R2"],
        "thresholds": [0.5],
    })
    assert response.status_code == 201, response.text
    run = response.json()
    assert run["config"]["scope"] == "narrowed"
    assert run["config"]["selected_types"] == ["R1", "R2"]
    assert run["results"][0]["status"] == "complete"
    assert run["results"][0]["selected_types"] == ["R1", "R2"]
