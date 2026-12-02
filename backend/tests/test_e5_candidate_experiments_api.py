"""HTTP contract for candidate-scoped E5 runs and reproducible replay."""
from pathlib import Path
from shutil import copyfile

import pytest
from fastapi.testclient import TestClient

from app.http import routes
from app.lattices.service import create as create_lattices
from app.main import app
from app.relationship_analysis import candidate_experiments
from app.relationship_analysis.candidate_experiments import _candidate_result

DATASET = "/api/datasets/aecommunity"
EXPERIMENTS = DATASET + "/relationship-analysis/experiments"
BASE = "https://example.org/ae-community/"
PEOPLE = [BASE + name for name in "ABCDE"]


@pytest.fixture
def study(monkeypatch, tmp_path):
    fixtures = Path(__file__).parent / "fixtures"
    for name in ("aecommunity.ttl", "aecommunity.json"):
        copyfile(fixtures / name, tmp_path / name)
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    client = TestClient(app)
    validation = client.post(DATASET + "/validations").json()
    create_lattices(routes.store, "aecommunity")
    return client, validation["version"]


def test_candidate_groups_merge_sources_and_exclude_strict_subsets():
    e4 = {"status": "complete", "people": PEOPLE,
          "distance_matrix": [[0 if i == j else .1 for j in range(5)] for i in range(5)],
          "threshold": .5, "minimum_size": 3,
          "communities": [PEOPLE], "retained_edge_count": 10}
    candidates = [
        {"concept_id": "large-1", "people": PEOPLE, "initial_concepts": ["i1"],
         "relation_attributes": ["r1"], "supporting_pairs": []},
        {"concept_id": "large-2", "people": PEOPLE, "initial_concepts": ["i2"],
         "relation_attributes": ["r2"], "supporting_pairs": []},
        {"concept_id": "small", "people": PEOPLE[:3], "initial_concepts": ["i3"],
         "relation_attributes": ["r3"], "supporting_pairs": []},
    ]
    result = _candidate_result(e4, candidates)
    assert [group["people"] for group in result["communities"]] == [PEOPLE]
    assert len(result["communities"][0]["candidate_sources"]) == 2
    assert [item["people"] for item in result["excluded_communities"]] == [PEOPLE[:3]]
    assert result["excluded_communities"][0]["candidate_sources"][0]["candidate_id"] == "small"
    assert result["overlapping_members"] == []


def test_duplicate_and_subset_sources_survive_http_json_flow(monkeypatch, tmp_path):
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    baseline = {"id": "a" * 32, "config": {
                    "mode": "E4", "minimum_size": 3, "selected_types": ["R1", "R2", "R3", "R4"],
                    "data_version": "snapshot", "weight_version": "weights",
                    "pair_interpretation": {},
                },
                "input_basis": {}, "results": [{
                    "status": "complete", "people": PEOPLE,
                    "distance_matrix": [[0 if i == j else .1 for j in range(5)] for i in range(5)],
                    "threshold": .5, "minimum_size": 3, "communities": [PEOPLE],
                    "retained_edge_count": 10,
                }]}
    candidates = [{"concept_id": name, "people": people,
                   "initial_concepts": ["initial-" + name],
                   "relation_attributes": ["relation-" + name], "supporting_pairs": []}
                  for name, people in (("first", PEOPLE), ("duplicate", PEOPLE),
                                       ("subset", PEOPLE[:3]))]
    monkeypatch.setattr(candidate_experiments, "create_experiment",
                        lambda *args, **kwargs: baseline)
    monkeypatch.setattr(candidate_experiments, "run_rca", lambda *args, **kwargs: {
        "minimum_size": 3, "initial_lattice_id": "lattice-1", "initial_concepts": [],
        "relation_attributes": [], "scaled_concepts": [], "candidates": candidates,
    })
    response = TestClient(app).post(EXPERIMENTS, json={
        "mode": "E5", "thresholds": [.5], "minimum_size": 3,
        "events": [], "start_date": "2026-01-01", "end_date": "2026-01-31",
        "observation_coverage": "complete",
    })
    assert response.status_code == 201, response.text
    run = response.json()
    result = run["results"][0]
    assert [group["people"] for group in result["communities"]] == [PEOPLE]
    assert {source["candidate_id"] for source in result["communities"][0]["candidate_sources"]} == {
        "first", "duplicate"}
    assert result["excluded_communities"][0]["people"] == PEOPLE[:3]
    assert result["excluded_communities"][0]["candidate_sources"][0]["candidate_id"] == "subset"
    fetched = TestClient(app).get(f"{EXPERIMENTS}/{run['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["results"] == run["results"]


def test_e5_uses_saved_e4_inputs_rca_sources_and_replays(study):
    client, version = study
    events = [{"people": PEOPLE[:2], "date": "2026-01-03", "primary_type": "R2"}]
    response = client.post(EXPERIMENTS, json={
        "data_version": version, "mode": "E5", "thresholds": [.2, .5],
        "minimum_size": 3, "events": events, "start_date": "2026-01-01",
        "end_date": "2026-01-31", "observation_coverage": "complete",
    })
    assert response.status_code == 201, response.text
    original = response.json()
    assert original["config"]["mode"] == "E5"
    assert original["config"]["rca_rounds"] == 1
    assert original["input_basis"]["initial_lattice_id"] == original["rca"]["initial_lattice_id"]
    assert original["config"]["events"] == events
    assert original["e4_run_id"]
    assert len(original["results"]) == 2
    assert [result["e4_threshold"] for result in original["results"]] == [.2, .5]
    assert all(result["status"] == "complete" for result in original["results"])
    for result in original["results"]:
        for group in result["communities"]:
            assert group["candidate_sources"]
            assert any(set(group["people"]) <= set(e4_group)
                       for e4_group in original["e4_results"][original["results"].index(result)]["communities"])
    fetched = client.get(f"{EXPERIMENTS}/{original['id']}")
    assert fetched.status_code == 200 and fetched.json() == original
    current = routes.store.directory / "aecommunity.ttl"
    current.write_bytes(current.read_bytes() + b"\n# newer current RDF\n")
    assert client.post(DATASET + "/validations").json()["version"] != version
    replay = client.post(f"{EXPERIMENTS}/{original['id']}/replay")
    assert replay.status_code == 201, replay.text
    assert replay.json()["parent_run_id"] == original["id"]
    assert replay.json()["results"] == original["results"]
    assert replay.json()["rca"]["candidates"] == original["rca"]["candidates"]
