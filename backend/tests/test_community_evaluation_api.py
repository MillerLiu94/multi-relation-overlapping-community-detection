"""HTTP evaluation of saved community covers and overlap membership."""
import json
from pathlib import Path
from shutil import copyfile

import pytest
from fastapi.testclient import TestClient

from app.http import routes
from app.lattices.service import create as create_lattices
from app.main import app
from app.relationship_analysis.evaluation import onmi_max

DATASET = "/api/datasets/aecommunity"
EXPERIMENTS = DATASET + "/relationship-analysis/experiments"
BASE = "https://example.org/ae-community/"
A, B, C, D, E = [BASE + person for person in "ABCDE"]
F = BASE + "F"
EXPECTED = [[A, B, C], [C, D, E]]


@pytest.fixture
def study(monkeypatch, tmp_path):
    fixtures = Path(__file__).parent / "fixtures"
    for name in ("aecommunity.ttl", "aecommunity.json"):
        copyfile(fixtures / name, tmp_path / name)
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    return TestClient(app), tmp_path


def create_run(client, threshold=.5):
    validation = client.post(DATASET + "/validations")
    response = client.post(EXPERIMENTS, json={
        "data_version": validation.json()["version"], "thresholds": [threshold],
    })
    assert response.status_code == 201, response.text
    return response.json()


def test_evaluation_scores_cover_and_reports_all_overlap_outcomes(study):
    client, directory = study
    run = create_run(client)
    assert run["results"][0]["communities"] == EXPECTED
    identical = client.post(f"{EXPERIMENTS}/{run['id']}/evaluation", json={
        "expected_communities": EXPECTED,
    })
    assert identical.status_code == 200
    assert identical.json()["results"][0]["onmi_max"] == 1
    path = directory / "community-experiments" / "aecommunity" / f"{run['id']}.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    saved["results"][0]["communities"] = [[A, B, C], [B, C, E]]
    saved["results"][0]["people"].append(F)
    path.write_text(json.dumps(saved), encoding="utf-8")

    scored = client.post(f"{EXPERIMENTS}/{run['id']}/evaluation", json={
        "expected_communities": [[A, C, D], [C, D, E]],
    })
    assert scored.status_code == 200, scored.text
    assert scored.json()["results"][0]["overlap"] == {
        "correct": [C], "missed": [D], "false_positive": [B],
    }
    assert scored.json()["results"][0]["onmi_max"] == onmi_max(
        [[A, C, D], [C, D, E]], [[A, B, C], [B, C, E]], [A, B, C, D, E, F])
    before = client.get(f"{EXPERIMENTS}/{run['id']}").json()
    changed = client.post(f"{EXPERIMENTS}/{run['id']}/evaluation", json={
        "expected_communities": EXPECTED,
    })
    assert changed.status_code == 200
    assert changed.json()["results"][0]["onmi_max"] != scored.json()["results"][0]["onmi_max"]
    assert client.get(f"{EXPERIMENTS}/{run['id']}").json() == before


def test_empty_and_incomplete_runs_have_required_evaluation_states(study):
    client, directory = study
    empty = create_run(client, 0.0)
    empty_path = directory / "community-experiments" / "aecommunity" / f"{empty['id']}.json"
    saved = json.loads(empty_path.read_text(encoding="utf-8"))
    saved["results"][0]["communities"] = []
    empty_path.write_text(json.dumps(saved), encoding="utf-8")
    both_empty = client.post(f"{EXPERIMENTS}/{empty['id']}/evaluation", json={
        "expected_communities": [],
    }).json()["results"][0]
    assert both_empty["onmi_max"] == 1
    empty_prediction = client.post(f"{EXPERIMENTS}/{empty['id']}/evaluation", json={
        "expected_communities": [[A, B]],
    }).json()["results"][0]
    assert empty_prediction["onmi_max"] == 0

    incomplete = create_run(client)
    path = directory / "community-experiments" / "aecommunity" / f"{incomplete['id']}.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    saved["results"][0]["status"] = "insufficient_data"
    saved["results"][0]["communities"] = None
    path.write_text(json.dumps(saved), encoding="utf-8")
    result = client.post(f"{EXPERIMENTS}/{incomplete['id']}/evaluation", json={
        "expected_communities": EXPECTED,
    }).json()["results"][0]
    assert result["onmi_max"] is None and result["overlap"] is None


def test_rejects_expected_people_outside_snapshot(study):
    client, _ = study
    run = create_run(client)
    response = client.post(f"{EXPERIMENTS}/{run['id']}/evaluation", json={
        "expected_communities": [["https://example.org/unknown"]],
    })
    assert response.status_code == 422


def test_evaluating_e5_does_not_change_candidate_records(study):
    client, _ = study
    version = client.post(DATASET + "/validations").json()["version"]
    create_lattices(routes.store, "aecommunity")
    response = client.post(EXPERIMENTS, json={
        "data_version": version, "mode": "E5", "thresholds": [.5],
        "events": [], "start_date": "2026-01-01", "end_date": "2026-01-31",
        "observation_coverage": "complete",
    })
    assert response.status_code == 201, response.text
    original = response.json()
    evaluation = client.post(f"{EXPERIMENTS}/{original['id']}/evaluation", json={
        "expected_communities": EXPECTED,
    })
    assert evaluation.status_code == 200, evaluation.text
    after = client.get(f"{EXPERIMENTS}/{original['id']}").json()
    assert after["results"] == original["results"]
    assert after["rca"]["candidates"] == original["rca"]["candidates"]
