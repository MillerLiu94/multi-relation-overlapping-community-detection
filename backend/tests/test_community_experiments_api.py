"""Persistence and replay checks for standard E3 threshold runs."""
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
A, B, C, D, E = [BASE + person for person in "ABCDE"]


@pytest.fixture
def study(monkeypatch, tmp_path):
    fixtures = Path(__file__).parent / "fixtures"
    for name in ("aecommunity.ttl", "aecommunity.json"):
        copyfile(fixtures / name, tmp_path / name)
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    return TestClient(app), tmp_path


def validated_version(client):
    response = client.post(DATASET + "/validations")
    assert response.status_code == 201, response.text
    assert response.json()["passed"]
    return response.json()["version"]


def test_saves_each_threshold_and_replays_original_snapshot(study):
    client, directory = study
    version = validated_version(client)
    response = client.post(EXPERIMENTS, json={
        "data_version": version, "thresholds": [0.2, 0.5], "minimum_size": 3,
    })
    assert response.status_code == 201, response.text
    original = response.json()
    assert original["config"]["data_version"] == version
    assert [item["threshold"] for item in original["results"]] == [0.2, 0.5]
    assert [item["retained_edge_count"] for item in original["results"]] == [1, 6]
    assert original["results"][0]["communities"] == []
    assert original["results"][1]["communities"] == [[A, B, C], [C, D, E]]

    changed_weights = client.post("/api/relationship-weights", json={
        "weights": {"R1": 1, "R2": 1, "R3": 4, "R4": 6},
    })
    assert changed_weights.status_code == 201
    assert changed_weights.json()["id"] != original["config"]["weight_version"]
    (directory / "aecommunity.ttl").write_text(
        (directory / "aecommunity.ttl").read_text(encoding="utf-8") + "\n# new current data\n",
        encoding="utf-8",
    )
    validated_version(client)
    replay = client.post(f"{EXPERIMENTS}/{original['id']}/replay")
    assert replay.status_code == 201, replay.text
    repeated = replay.json()
    assert repeated["parent_run_id"] == original["id"]
    assert repeated["config"] == original["config"]
    assert repeated["results"] == original["results"]
    fetched = client.get(f"{EXPERIMENTS}/{original['id']}")
    assert fetched.status_code == 200 and fetched.json() == original


def test_frequency_weighted_e4_compares_and_replays_known_frequency_case(study):
    client, _ = study
    version = validated_version(client)
    events = ([{"people": [A, B], "date": "2026-01-03", "primary_type": "R2"}]
              + [{"people": [D, E], "date": f"2026-01-0{day}", "primary_type": "R4"}
                 for day in range(3, 7)]
              + [{"people": [C, A], "date": "2026-01-08", "primary_type": "R3"}])
    response = client.post(EXPERIMENTS, json={
        "data_version": version, "thresholds": [0.2, 0.5], "minimum_size": 3,
        "mode": "E4", "events": events, "start_date": "2026-01-01",
        "end_date": "2026-01-31", "observation_coverage": "complete",
    })
    assert response.status_code == 201, response.text
    original = response.json()
    e4 = original["results"]
    assert next(row for row in e4[0]["results"] if row["people"] == [A, B])["distance"] == 0.2
    assert next(row for row in e4[0]["results"] if row["people"] == [A, C])["distance"] == 1 / 6
    assert [result["retained_edge_count"] for result in e4] == [3, 6]
    assert e4[0]["communities"] == []
    assert e4[1]["communities"] == [[A, B, C], [C, D, E]]
    assert [result["retained_edge_count"] for result in original["comparison_results"]] == [1, 6]
    assert original["comparison_results"][1]["communities"] == [[A, B, C], [C, D, E]]
    assert original["config"]["events"] == events

    replay = client.post(f"{EXPERIMENTS}/{original['id']}/replay")
    assert replay.status_code == 201, replay.text
    assert replay.json()["results"] == original["results"]
    assert replay.json()["comparison_results"] == original["comparison_results"]


def test_insufficient_pair_interpretation_is_saved_for_replay(study):
    client, directory = study
    metadata_path = directory / "aecommunity.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata["generation_status"]["friends"] = "unknown"
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
    version = validated_version(client)

    response = client.post(EXPERIMENTS, json={
        "data_version": version, "thresholds": [0.2, 0.5],
    })
    assert response.status_code == 201, response.text
    original = response.json()
    assert all(result["status"] == "insufficient_data" for result in original["results"])
    assert all(result["communities"] is None for result in original["results"])
    replay = client.post(f"{EXPERIMENTS}/{original['id']}/replay")
    assert replay.status_code == 201, replay.text
    assert replay.json()["results"] == original["results"]


def test_missing_saved_rdf_version_returns_clear_replay_error(study):
    client, directory = study
    version = validated_version(client)
    response = client.post(EXPERIMENTS, json={
        "data_version": version, "thresholds": [0.2, 0.5],
    })
    assert response.status_code == 201, response.text
    run_id = response.json()["id"]
    (directory / "versions" / "aecommunity" / f"{version}.ttl").unlink()
    with (directory / "aecommunity.ttl").open("a", encoding="utf-8") as rdf:
        rdf.write("\n# newer snapshot\n")

    replay = client.post(f"{EXPERIMENTS}/{run_id}/replay")
    assert replay.status_code == 404
    assert "輸入版本" in replay.json()["detail"]
