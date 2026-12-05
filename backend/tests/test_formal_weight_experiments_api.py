"""Formal weight experiment snapshots remain readable across version changes."""
import json

import app.relationship_analysis.stage_weights as stage_weight_module
from tests.test_stage_weights_api import prepare, submit

EXPERIMENTS = "{}/formal-weight-experiments"


def prepare_job(monkeypatch, tmp_path, mode="rdfs-with-custom-rules"):
    client, inputs = prepare(monkeypatch, tmp_path)
    url = submit(client, inputs, mode)
    job_id = url.rsplit("/", 1)[1]
    return client, tmp_path, url, f"{url}/formal-weight-experiments", job_id


def test_saves_single_stage_output_and_input_versions(monkeypatch, tmp_path):
    client, _, job_url, experiments, job_id = prepare_job(monkeypatch, tmp_path)
    response = client.post(experiments, json={"stages": ["S2"]})
    assert response.status_code == 201, response.text
    record = response.json()
    job = client.get(job_url).json()
    assert record["job_id"] == job_id
    assert record["config"] == {
        "stages": ["S2"], "people": None, "data_version": job["data_version"],
        "schema_id": job["schema_id"], "schema_version": job["schema_version"],
        "rule_version": job["rule_version"],
        "weight_version": record["result"]["weight_profile"]["id"],
    }
    assert record["result"] == client.get(f"{job_url}/stage-weights/S2").json()
    assert len(record["result"]["pairs"]) > 0
    assert client.get(experiments).json() == [{
        key: record[key] for key in ("id", "created_at", "config")
    }]


def test_saves_comparison_pairs_and_downloads_unchanged_snapshot(monkeypatch, tmp_path):
    client, directory, job_url, experiments, _ = prepare_job(monkeypatch, tmp_path)
    response = client.post(experiments, json={"stages": ["S0", "S1", "S2"]})
    assert response.status_code == 201, response.text
    original = response.json()
    result = original["result"]
    assert [row["stage"] for row in result["stages"]] == ["S0", "S1", "S2"]
    assert all(stage["pairs"] for stage in result["stages"])
    assert all("issues" in stage and "coverage" in stage for stage in result["stages"])
    assert result["stages"][2]["pairs"]
    assert any(pair["relationships"]["R1"]["supporting_facts"]
               for pair in result["stages"][2]["pairs"])
    assert result["changes"][1]["relationships"]["R1"]["added"] > 0

    rdf_path = directory / "study.ttl"
    rdf_path.write_text(rdf_path.read_text(encoding="utf-8") + "\n# newer RDF\n", encoding="utf-8")
    history = client.get("/api/datasets/study/history").json()
    assert history["current_version"] != original["config"]["data_version"]
    weights = client.post("/api/relationship-weights", json={
        "weights": {"R1": 9, "R2": 8, "R3": 7, "R4": 6},
    })
    assert weights.status_code == 201
    assert weights.json()["id"] != original["config"]["weight_version"]
    monkeypatch.setattr(stage_weight_module, "EXAMPLE", weights.json())
    changed = client.get(f"{job_url}/stage-weights/S2").json()
    assert changed["weight_profile"] == weights.json()

    fetched = client.get(f"{experiments}/{original['id']}")
    downloaded = client.get(f"{experiments}/{original['id']}/download")
    assert fetched.status_code == 200 and fetched.json() == original
    assert downloaded.status_code == 200
    assert downloaded.headers["content-type"].startswith("application/json")
    assert json.loads(downloaded.content) == original
    assert "attachment" in downloaded.headers["content-disposition"]
    assert client.get(f"{job_url}/stage-weight-comparison",
                      params=[("stage", "S0"), ("stage", "S1")]).status_code == 200


def test_rejects_invalid_or_unavailable_stage_selections(monkeypatch, tmp_path):
    client, _, _, experiments, _ = prepare_job(monkeypatch, tmp_path, "standard-rdfs")
    assert client.post(experiments, json={"stages": ["S0", "S0"]}).status_code == 409
    assert client.post(experiments, json={"stages": ["S0", "S2"]}).status_code == 409
