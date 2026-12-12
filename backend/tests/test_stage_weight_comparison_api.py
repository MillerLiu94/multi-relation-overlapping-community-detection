import random
from itertools import combinations

from app.http import routes
from app.validation.history import snapshot
from tests.test_inference_replay import wait_for_job
from tests.test_stage_weights_api import ACCEPTANCE, ACCEPTANCE_IRI, prepare

JOBS = "/api/datasets/study/inference-jobs"


def _submit(client, inputs, mode="rdfs-with-custom-rules"):
    response = client.post(JOBS, json={**inputs, "mode": mode})
    assert response.status_code == 202, response.text
    url = f'{JOBS}/{response.json()["id"]}'
    assert wait_for_job(client, url)["status"] == "completed"
    return url


def _compare(client, url, stages, *people):
    params = [("stage", stage) for stage in stages]
    params.extend(("person", person) for person in people)
    response = client.get(f"{url}/stage-weight-comparison", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_first_round_stages_compare_pair_weights_and_relation_deltas(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    (tmp_path / "study.ttl").write_bytes(ACCEPTANCE.read_bytes())
    inputs["data_version"], _, _ = snapshot(routes.store, "study")
    url = _submit(client, inputs)
    a, b = (ACCEPTANCE_IRI + name for name in "AB")

    result = _compare(client, url, ["S0", "S1", "S2"], a, b)

    assert [row["stage"] for row in result["stages"]] == ["S0", "S1", "S2"]
    assert {person["id"] for person in result["people"]} >= {a, b}
    assert all(row["people"] == result["people"] for row in result["stages"])
    assert all(row["data_version"] == result["data_version"] for row in result["stages"])
    assert result["schema_id"] == inputs["schema_id"]
    assert result["schema_version"] == inputs["schema_version"]
    assert all(row["schema_id"] == result["schema_id"]
               and row["schema_version"] == result["schema_version"]
               and row["rule_version"] == result["rule_version"] for row in result["stages"])
    assert all(row["weight_profile"] == result["weight_profile"] for row in result["stages"])
    assert [row["pair"]["total_weight"] for row in result["stages"]] == [0, 5, 8]
    assert all(row["fact_state"] == "available" for row in result["stages"])
    assert [row["pair"]["relationships"]["R4"]["fact_status"]
            for row in result["stages"]] == ["not_acquired", "acquired", "acquired"]
    assert all(row["coverage_complete"] is False for row in result["stages"])
    assert all("coverage" in row and "issues" in row for row in result["stages"])
    s0_s1, s1_s2 = result["changes"]
    assert (s0_s1["from_stage"], s0_s1["to_stage"]) == ("S0", "S1")
    assert s0_s1["relationships"]["R4"]["added"] >= 1
    assert s0_s1["relationships"]["R4"]["removed"] == 0
    assert s1_s2["relationships"]["R1"]["added"] >= 1
    assert s1_s2["relationships"]["R2"]["added"] >= 1
    assert s1_s2["relationships"]["R4"]["added"] == 0
    assert all(set(change["relationships"]) == {"R1", "R2", "R3", "R4"}
               for change in result["changes"])
    assert result["stages"][1]["pair"]["relationships"]["R4"]["supporting_facts"]
    assert result["stages"][2]["pair"]["relationships"]["R1"]["supporting_facts"]


def test_rdfs_only_job_compares_s0_and_s1(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    (tmp_path / "study.ttl").write_bytes(ACCEPTANCE.read_bytes())
    inputs["data_version"], _, _ = snapshot(routes.store, "study")
    url = _submit(client, inputs, "standard-rdfs")

    result = _compare(client, url, ["S0", "S1"])

    assert [row["stage"] for row in result["stages"]] == ["S0", "S1"]
    assert result["available_stages"] == ["S0", "S1"]
    assert len(result["changes"]) == 1
    assert all("added" in row and "removed" in row
               for row in result["changes"][0]["relationships"].values())
    assert "pairs" not in result["stages"][0]


def test_fixed_seed_synthetic_pairs_show_zero_rdfs_delta(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    rng = random.Random(731)
    people = [f"https://example.org/synthetic/P{index}" for index in range(12)]
    edges = rng.sample(list(combinations(people, 2)), 9)
    isolated = set(people) - {person for edge in edges for person in edge}
    assert isolated
    triples = [f"<{person}> a <http://xmlns.com/foaf/0.1/Person> ." for person in people]
    triples.extend(f"<{first}> <http://purl.org/vocab/relationship/friendOf> <{second}> ."
                   for first, second in edges)
    (tmp_path / "study.ttl").write_text("\n".join(triples), encoding="utf-8")
    inputs["data_version"], _, _ = snapshot(routes.store, "study")
    url = _submit(client, inputs, "standard-rdfs")

    result = _compare(client, url, ["S0", "S1"])
    delta = result["changes"][0]["relationships"]["R3"]

    assert isolated <= {person["id"] for person in result["people"]}
    assert delta == {"previous_pairs": 9, "current_pairs": 9, "added": 0, "removed": 0}
    assert all(counts["added"] == counts["removed"] == 0
               for counts in result["changes"][0]["relationships"].values())


def test_comparison_rejects_repeated_or_unavailable_stages(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    url = _submit(client, inputs, "standard-rdfs")

    duplicate = client.get(f"{url}/stage-weight-comparison", params=[
        ("stage", "S0"), ("stage", "S0"),
    ])
    unavailable = client.get(f"{url}/stage-weight-comparison", params=[
        ("stage", "S0"), ("stage", "S2"),
    ])

    assert duplicate.status_code == 409
    assert unavailable.status_code == 409
