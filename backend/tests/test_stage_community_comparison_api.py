import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.datasets.store import DatasetStore
from app.http import routes
from app.lattices.service import create as create_lattices
from app.main import app
from tests.test_inference_replay import wait_for_job

FIXTURES = Path(__file__).parent / "fixtures"
DATASET = "/api/datasets"
EX = "https://example.org/ae-community/"


def _completed_comparison(client, dataset_id):
    validation = client.post(f"{DATASET}/{dataset_id}/validations").json()
    assert validation["passed"]
    schema = client.get("/api/inference-schemas").json()[0]
    jobs = f"{DATASET}/{dataset_id}/inference-jobs"
    submitted = client.post(jobs, json={
        "data_version": validation["version"], "schema_id": schema["id"],
        "schema_version": schema["version"], "mode": "rdfs-with-custom-rules",
    })
    assert submitted.status_code == 202, submitted.text
    job_url = f"{jobs}/{submitted.json()['id']}"
    assert wait_for_job(client, job_url)["status"] == "completed"
    comparison = client.get(f"{job_url}/stage-community-comparison",
                            params=[("stage", stage) for stage in ("S0", "S1", "S2")])
    assert comparison.status_code == 200, comparison.text
    result = comparison.json()
    assert result["job_id"] == submitted.json()["id"]
    assert result["inference_record"]["data_version"] == result["data_version"]
    assert result["weight_profile"]["weights"] == {"R1": 1, "R2": 2, "R3": 3, "R4": 5}
    assert (result["threshold"], result["minimum_size"]) == (0.5, 3)
    assert result["people"] == [EX + name for name in "ABCDE"]
    return result


def _pair(stage, first, second):
    names = {EX + first, EX + second}
    return next(row for row in stage["pair_results"] if set(row["people"]) == names)


def _assert_scaled_from_initial(result, stage):
    rca = stage["rca"]
    concepts = {row["id"]: row for row in result["initial_concepts"]}
    attributes = {(row["initial_concept_id"], row["type"]): row
                  for row in rca["relation_attributes"]}
    assert set(attributes) == {(key, kind) for key in concepts for kind in result["selected_types"]}
    scaled = {tuple(row["objects"]): row for row in rca["scaled_concepts"]}
    for (concept_id, kind), attribute in attributes.items():
        extent = set(concepts[concept_id]["objects"])
        supporting_pairs = sorted(
            [first, second] for row in stage["pair_results"]
            if row["relationships"][kind]["status"] == "established" and row["status"] != "self"
            for first, second in (row["people"], row["people"][::-1]) if second in extent
        )
        assert attribute["supporting_pairs"] == supporting_pairs
        assert attribute["objects"] == sorted({first for first, _ in supporting_pairs})
        assert attribute["id"] in scaled[tuple(attribute["objects"])]["attributes"]
    for candidate in rca["candidates"]:
        assert candidate["concept_id"] == scaled[tuple(candidate["people"])]["id"]
        assert candidate["initial_concepts"]
        assert set(candidate["initial_concepts"]) <= concepts.keys()


@pytest.mark.parametrize(("dataset_id", "ttl", "metadata"), [
    ("aecommunity", "aecommunity.ttl", "aecommunity.json"),
    ("aecommunitySibling", "aecommunity-sibling.ttl", "aecommunity-sibling.json"),
])
def test_five_person_stage_communities_and_rca_share_one_job(
        monkeypatch, tmp_path, dataset_id, ttl, metadata):
    store = DatasetStore(tmp_path)
    monkeypatch.setattr(routes, "store", store)
    (tmp_path / f"{dataset_id}.ttl").write_bytes((FIXTURES / ttl).read_bytes())
    (tmp_path / f"{dataset_id}.json").write_bytes((FIXTURES / metadata).read_bytes())

    with TestClient(app) as client:
        result = _completed_comparison(client, dataset_id)
        listed = next(row for row in client.get("/api/datasets").json()
                      if row["id"] == dataset_id)
        assert (listed["config"]["students"], listed["config"]["teachers"]) == (5, 0)

    assert [stage["stage"] for stage in result["stages"]] == ["S0", "S1", "S2"]
    assert all(stage["fact_state"] == "available" and stage["coverage_complete"]
               for stage in result["stages"])
    assert all(stage["analysis_status"] == "complete" for stage in result["stages"])
    assert all(stage["rca"]["binary_relations"]["people"] == result["people"]
               for stage in result["stages"])
    assert _pair(result["stages"][0], "A", "B")["relationships"]["R1"]["status"] == "not_established"
    assert result["initial_concepts"]
    for stage in result["stages"]:
        _assert_scaled_from_initial(result, stage)
    if dataset_id == "aecommunity":
        assert {"R1", "R2"} <= set(result["stages"][0]["empty_valid_types"])

    final = result["stages"][2]
    assert final["retained_edge_count"] == 6
    expected = [[EX + name for name in group] for group in ("ABC", "CDE")]
    assert final["communities"] == expected
    assert final["overlapping_members"] == [EX + "C"]
    if dataset_id == "aecommunitySibling":
        assert _pair(result["stages"][0], "D", "E")["distance"] == "infinity"
        assert _pair(result["stages"][1], "D", "E")["distance"] == pytest.approx(1 / 5)
    else:
        assert (result["stages"][0]["retained_edge_count"]
                == result["stages"][1]["retained_edge_count"])


def test_sibling_variant_infers_r4_and_incomplete_coverage_stays_unknown(monkeypatch, tmp_path):
    store = DatasetStore(tmp_path)
    monkeypatch.setattr(routes, "store", store)
    (tmp_path / "aecommunitySibling.ttl").write_bytes(
        (FIXTURES / "aecommunity-sibling.ttl").read_bytes())
    metadata = json.loads((FIXTURES / "aecommunity-sibling.json").read_text(encoding="utf-8"))
    metadata["generation_status"]["blood"] = "unknown"
    (tmp_path / "aecommunitySibling.json").write_text(json.dumps(metadata), encoding="utf-8")

    with TestClient(app) as client:
        result = _completed_comparison(client, "aecommunitySibling")

    s0, s1, _ = result["stages"]
    assert _pair(s0, "D", "E")["status"] == "insufficient_data"
    assert _pair(s0, "D", "E")["distance"] is None
    assert s0["analysis_status"] == "insufficient_data"
    assert _pair(s0, "A", "D")["relationships"]["R4"]["status"] == "unknown"
    assert _pair(s0, "A", "D")["relationships"]["R4"]["coverage_status"] == "unknown"
    assert {kind for kind, item in _pair(s0, "A", "D")["relationships"].items()
            if item["status"] == "unknown"} == {"R4"}
    assert _pair(s1, "D", "E")["distance"] == pytest.approx(1 / 5)
    assert s1["analysis_status"] == "insufficient_data"
    assert {row["type"] for row in s1["rca"]["insufficient_types"]} == {"R4"}
    assert s1["rca"]["binary_relations"]["absence_interpretation"]["R4"] == "unknown"
    assert {tuple(pair) for row in s1["rca"]["relation_attributes"] if row["type"] == "R4"
            for pair in row["supporting_pairs"]} == {(EX + "D", EX + "E"), (EX + "E", EX + "D")}
    assert all(row["type"] != "R4" for row in s0["rca"]["relation_attributes"])
    assert any(item["people"] == [EX + "A", EX + "D"] and item["type"] == "R4"
               for item in s0["missing"])
    for stage in result["stages"]:
        assert stage["rca"]["initial_lattice_id"] == result["initial_lattice_id"]
        assert stage["rca"]["pair_version"] == stage["pair_version"]
        assert stage["pair_input"]["coverage"]["R4"] == "unknown"
        assert stage["rca"]["inference_source"]["stage"] == stage["stage"]
    assert s1["rca"]["pair_version"] != s0["rca"]["pair_version"]


def test_stage_comparison_pins_shared_lattice_and_each_pair_version(monkeypatch, tmp_path):
    store = DatasetStore(tmp_path)
    monkeypatch.setattr(routes, "store", store)
    for name in ("aecommunity.ttl", "aecommunity.json"):
        (tmp_path / name).write_bytes((FIXTURES / name).read_bytes())

    with TestClient(app) as client:
        validation = client.post(DATASET + "/aecommunity/validations").json()
        pinned = create_lattices(routes.store, "aecommunity")
        result = _completed_comparison(client, "aecommunity")
        latest = client.get(DATASET + "/aecommunity/lattices").json()

    assert validation["passed"]
    assert result["initial_lattice_id"] == pinned["id"] == latest["id"]
    assert result["initial_lattice"]["id"] == result["initial_lattice_id"]
    assert result["initial_lattice"]["data_version"] == result["data_version"]
    assert result["initial_lattice"]["concept_count"] == len(result["initial_concepts"])
    assert result["initial_lattice_version"] == result["data_version"]
    assert result["stages"][0]["person_context"] == result["initial_context"]
    for stage in result["stages"]:
        rca = stage["rca"]
        assert stage["initial_lattice_id"] == result["initial_lattice_id"]
        assert rca["initial_lattice_id"] == result["initial_lattice_id"]
        assert rca["initial_lattice"] == result["initial_lattice"]
        assert stage["initial_lattice_version"] == result["initial_lattice_version"]
        assert rca["initial_lattice_version"] == result["initial_lattice_version"]
        assert stage["pair_version"].startswith("pairs-v1-")
        assert rca["pair_version"] == stage["pair_version"]
        assert stage["pair_input"] == rca["pair_input"]
        assert stage["pair_input"]["input_source"] == "inference_stage"
        assert stage["inference_source"]["job_id"] == result["job_id"]
        assert stage["inference_source"]["stage"] == stage["stage"]
        assert rca["inference_source"] == stage["inference_source"]
        assert stage["source_stage"] == stage["stage"] == rca["source_stage"]
        assert {row["uri"] for row in stage["person_context"]["people"]} == set(result["people"])
        assert stage["person_context"]["attributes"]
        assert rca["relation_attributes"] and rca["scaled_concepts"]
        assert "candidates" in rca and "excluded_concepts" in rca
        assert "communities" in stage and "supporting_pairs" in rca["relation_attributes"][0]
    assert len({stage["pair_version"] for stage in result["stages"]}) == 3
