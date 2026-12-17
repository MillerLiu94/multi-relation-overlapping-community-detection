"""HTTP contracts for E5 provenance, community sources, and pinned replay."""
import json
from pathlib import Path
from shutil import copyfile

import pytest
from fastapi.testclient import TestClient

from app.http import routes
from app.lattices.service import create as create_lattices
from app.main import app

FIXTURES = Path(__file__).parent / "fixtures"
DATASET = "/api/datasets/aecommunity"
EXPERIMENTS = DATASET + "/relationship-analysis/experiments"
EX = "https://example.org/ae-community/"


@pytest.fixture
def study(monkeypatch, tmp_path):
    for name in ("aecommunity.ttl", "aecommunity.json"):
        copyfile(FIXTURES / name, tmp_path / name)
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    client = TestClient(app)
    validation = client.post(DATASET + "/validations").json()
    assert validation["passed"]
    create_lattices(routes.store, "aecommunity")
    return client, tmp_path, validation["version"]


def _payload(version, **overrides):
    payload = {
        "data_version": version, "mode": "E5", "thresholds": [0.5],
        "minimum_size": 3, "events": [], "start_date": "2026-01-01",
        "end_date": "2026-01-31", "observation_coverage": "complete",
    }
    payload.update(overrides)
    return payload


def _create_e5(client, version, **overrides):
    response = client.post(EXPERIMENTS, json=_payload(version, **overrides))
    assert response.status_code == 201, response.text
    record = response.json()
    fetched = client.get(f"{EXPERIMENTS}/{record['id']}")
    assert fetched.status_code == 200 and fetched.json() == record
    return record


def test_e5_community_sources_trace_to_lattice_attributes_and_support(study):
    client, _, version = study
    record = _create_e5(client, version)
    rca, result = record["rca"], record["results"][0]
    e4 = record["e4_results"][0]
    assert record["config"]["thresholds"] == [0.5]
    assert result["e4_threshold"] == e4["threshold"] == 0.5
    assert result["minimum_size"] == e4["minimum_size"] == 3
    assert record["config"]["rca_minimum_size"] == 3
    assert result["communities"]
    initial_by_id = {row["id"]: row for row in rca["initial_concepts"]}
    attributes = {row["id"]: row for row in rca["relation_attributes"]}
    candidates = {row["concept_id"]: row for row in rca["candidates"]}
    assert any(set(group["people"]) == {EX + name for name in "ABC"}
               for group in result["communities"])
    for group in result["communities"]:
        assert group["candidate_sources"]
        for source in group["candidate_sources"]:
            candidate = candidates[source["candidate_id"]]
            assert set(group["people"]) <= set(candidate["people"])
            assert source["initial_concepts"] == candidate["initial_concepts"]
            assert source["relation_attributes"] == candidate["relation_attributes"]
            assert source["supporting_pairs"] == candidate["supporting_pairs"]
            for concept_id in source["initial_concepts"]:
                assert concept_id in initial_by_id
            supported_pairs = {
                tuple(pair) for attribute_id in source["relation_attributes"]
                for pair in attributes[attribute_id]["supporting_pairs"]}
            assert set(map(tuple, source["supporting_pairs"])) <= supported_pairs
            for attribute_id in source["relation_attributes"]:
                attribute = attributes[attribute_id]
                assert attribute["initial_concept_id"] in source["initial_concepts"]


def test_formal_e5_records_separate_lattice_and_pair_versions(study):
    client, directory, version = study
    record = _create_e5(client, version)
    rca, basis = record["rca"], record["input_basis"]
    assert rca["initial_lattice_id"] == basis["initial_lattice_id"]
    assert rca["initial_lattice"]["id"] == rca["initial_lattice_id"]
    assert rca["initial_lattice"]["data_version"] == version
    assert rca["pair_version"].startswith("pairs-v1-")
    assert basis["pair_version"] == rca["pair_version"]
    assert rca["pair_input"]["version"] == rca["pair_version"]
    assert rca["pair_input"]["data_version"] == version
    assert rca["pair_input"]["input_source"] == "snapshot_analysis"
    assert rca["pair_input"]["source_analysis"] == {
        "rule_version": record["config"]["rule_version"],
        "strategy_version": record["config"]["strategy_version"],
        "schema_version": record["config"]["schema_version"],
    }
    assert basis["pair_input"] == rca["pair_input"]
    assert rca["scaling_rule"] == basis["scaling_rule"] == "one_round_existential"
    assert record["config"]["scaling_rule"] == rca["scaling_rule"]
    assert record["config"]["candidate_rule"] == basis["candidate_rule"]
    assert rca["inference_job_id"] is None and rca["source_stage"] is None
    assert rca["inference_source"] is None
    lattice_path = (directory / "lattices" / "aecommunity"
                    / f"{rca['initial_lattice_id']}.json")
    saved_lattice = json.loads(lattice_path.read_text(encoding="utf-8"))
    assert saved_lattice["version"] == version


def test_formal_e5_replay_uses_saved_versions_after_current_switch(study):
    client, directory, version = study
    events = [{"people": [EX + "A", EX + "B"], "date": "2026-01-03",
               "primary_type": "R2"}]
    weights = client.post("/api/relationship-weights", json={
        "weights": {"R1": 1, "R2": 3, "R3": 4, "R4": 6}}).json()
    record = _create_e5(client, version, events=events, weight_version=weights["id"])
    assert record["config"]["weight_version"] == weights["id"]
    client.post("/api/relationship-weights", json={
        "weights": {"R1": 2, "R2": 4, "R3": 5, "R4": 7}})
    ttl_path = directory / "aecommunity.ttl"
    ttl_path.write_text(ttl_path.read_text(encoding="utf-8") + "\n# newer snapshot\n",
                        encoding="utf-8")
    new_version = client.post(DATASET + "/validations").json()["version"]
    assert new_version != version
    create_lattices(routes.store, "aecommunity")
    fetched = client.get(f"{EXPERIMENTS}/{record['id']}")
    assert fetched.status_code == 200 and fetched.json() == record
    replay = client.post(f"{EXPERIMENTS}/{record['id']}/replay")
    assert replay.status_code == 201, replay.text
    replayed = replay.json()
    assert replayed["parent_run_id"] == record["id"]
    assert replayed["config"] == record["config"]
    assert replayed["input_basis"] == record["input_basis"]
    assert replayed["rca"] == record["rca"]
    assert replayed["e4_results"] == record["e4_results"]
    assert replayed["results"] == record["results"]
