"""由已完成推理階段取得正式 E5 輸入的 HTTP 契約。"""
import json

import pytest

from app.http import routes
from app.lattices.service import create as create_lattices
from tests.formal_e5_helpers import (
    AE_DATASET as DATASET, AE_EXPERIMENTS as EXPERIMENTS, AE_EX as EX,
    create_e5_for_version as _create_e5, e5_payload as _payload,
    setup_aecommunity,
)
from tests.test_inference_replay import wait_for_job


@pytest.fixture
def study(monkeypatch, tmp_path):
    return setup_aecommunity(monkeypatch, tmp_path)


def _completed_job(client, version):
    schema = client.get("/api/inference-schemas").json()[0]
    jobs = DATASET + "/inference-jobs"
    submitted = client.post(jobs, json={
        "data_version": version, "schema_id": schema["id"],
        "schema_version": schema["version"], "mode": "rdfs-with-custom-rules",
    })
    assert submitted.status_code == 202, submitted.text
    job_id = submitted.json()["id"]
    job = wait_for_job(client, f"{jobs}/{job_id}")
    assert job["status"] == "completed"
    return job_id, job


def test_formal_e5_uses_completed_inference_stage_pairs_and_provenance(study):
    client, _, version = study
    job_id, job = _completed_job(client, version)
    record = _create_e5(client, version, inference_job_id=job_id, source_stage="S0")
    rca, basis = record["rca"], record["input_basis"]
    assert record["config"]["inference_job_id"] == job_id
    assert record["config"]["source_stage"] == "S0"
    for container in (rca, basis):
        assert container["inference_job_id"] == job_id
        assert container["source_stage"] == "S0"
        source = container["inference_source"]
        assert source["job_id"] == job_id
        assert source["stage"] == "S0"
        assert source["status"] == "completed"
        assert source["data_version"] == version
        assert source["schema_id"] == job["schema_id"]
        assert source["schema_version"] == job["schema_version"]
        assert source["mode"] == job["mode"]
        assert source["rule_version"] == job["rule_version"]
    assert rca["input_source"] == "inference_stage"
    assert rca["pair_input"]["input_source"] == "inference_stage"
    pairs = rca["binary_relations"]["pairs"]
    assert pairs["R1"] == [] and pairs["R2"] == []
    assert {frozenset(pair) for pair in pairs["R3"]} == {
        frozenset((EX + "A", EX + "C")), frozenset((EX + "C", EX + "E"))}
    assert {frozenset(pair) for pair in pairs["R4"]} == {
        frozenset((EX + "D", EX + "E"))}
    assert rca["formal_e5"] is True and rca["status"] == "complete"
    assert rca["pair_version"] == basis["pair_version"]
    assert basis["initial_lattice_id"] == rca["initial_lattice_id"]
    s2 = _create_e5(client, version, inference_job_id=job_id, source_stage="S2")
    assert len(s2["rca"]["binary_relations"]["pairs"]["R1"]) == 2
    assert len(s2["rca"]["binary_relations"]["pairs"]["R2"]) == 3
    assert s2["rca"]["inference_source"]["stage"] == "S2"
    assert s2["rca"]["pair_version"] != rca["pair_version"]


def test_stage_sourced_formal_e5_replays_after_current_switch(study):
    client, directory, version = study
    job_id, _ = _completed_job(client, version)
    original = _create_e5(client, version, inference_job_id=job_id, source_stage="S2")
    ttl_path = directory / "aecommunity.ttl"
    ttl_path.write_text(ttl_path.read_text(encoding="utf-8") + "\n# newer snapshot\n",
                        encoding="utf-8")
    assert client.post(DATASET + "/validations").json()["version"] != version
    create_lattices(routes.store, "aecommunity")
    fetched = client.get(f"{EXPERIMENTS}/{original['id']}")
    assert fetched.status_code == 200 and fetched.json() == original
    replay = client.post(f"{EXPERIMENTS}/{original['id']}/replay")
    assert replay.status_code == 201, replay.text
    replayed = replay.json()
    assert replayed["config"] == original["config"]
    assert replayed["input_basis"] == original["input_basis"]
    assert replayed["rca"] == original["rca"]
    assert replayed["e4_results"] == original["e4_results"]
    assert replayed["results"] == original["results"]


def test_stage_source_requires_existing_job_and_valid_stage(study):
    client, _, version = study
    missing = client.post(EXPERIMENTS, json=_payload(
        version, inference_job_id="a" * 32, source_stage="S0"))
    assert missing.status_code == 404
    invalid_stage = client.post(EXPERIMENTS, json=_payload(
        version, inference_job_id="a" * 32, source_stage="S9"))
    assert invalid_stage.status_code == 422
    missing_stage = client.post(EXPERIMENTS, json=_payload(
        version, inference_job_id="a" * 32))
    assert missing_stage.status_code == 422


def test_stage_sourced_replay_checks_saved_pair_version(study):
    client, _, version = study
    job_id, _ = _completed_job(client, version)
    record = _create_e5(client, version, inference_job_id=job_id, source_stage="S0")
    path = (routes.store.directory / "community-experiments" / "aecommunity"
            / f"{record['id']}.json")
    saved = json.loads(path.read_text(encoding="utf-8"))
    saved["input_basis"]["pair_version"] = "pairs-v1-" + "0" * 64
    path.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
    response = client.post(f"{EXPERIMENTS}/{record['id']}/replay")
    assert response.status_code == 422
    assert "逐類配對版本" in response.json()["detail"]
