"""五人案例的正式 E5 建立、查回及重跑回歸契約。"""
from tests.formal_e5_helpers import (
    EXPERIMENTS, create_e5, e5_payload, five_graph, people, setup_study,
)


def _members(names):
    return tuple(sorted(str(people()[name]) for name in names))


def test_five_person_candidates_keep_scope_flags_sources_and_replay(
        monkeypatch, tmp_path):
    client, version = setup_study(monkeypatch, tmp_path, five_graph())
    record = create_e5(client, e5_payload(version))
    rca = record["rca"]
    assert record["formal_e5"] is True
    assert rca["status"] == "complete"
    candidates = {tuple(sorted(row["people"])): row for row in rca["candidates"]}
    assert set(candidates) == {_members("PQR"), _members("PQRS")}

    pqr, pqrs = candidates[_members("PQR")], candidates[_members("PQRS")]
    assert pqr["eligible"] is True
    assert pqr["relation_attributes_narrowed"] is False
    assert pqr["original_attribute_people"] == list(_members("PQR"))
    assert pqr["full_intent_people"] == list(_members("PQR"))
    assert pqrs["eligible"] is True
    assert pqrs["relation_attributes_narrowed"] is True
    assert pqrs["original_attribute_people"] == list(_members("PQRST"))
    assert pqrs["full_intent_people"] == list(_members("PQRS"))

    attributes = {row["id"]: row for row in rca["relation_attributes"]}
    for candidate in candidates.values():
        assert candidate["initial_concepts"]
        assert candidate["relation_attributes"]
        assert candidate["supporting_pairs"]
        supported = {
            tuple(pair) for attribute_id in candidate["relation_attributes"]
            for pair in attributes[attribute_id]["supporting_pairs"]
        }
        assert {tuple(pair) for pair in candidate["supporting_pairs"]} <= supported
        assert set(candidate["initial_concepts"]) <= {
            concept["id"] for concept in rca["initial_concepts"]}
    assert record["results"][0]["status"] == "complete"
    assert record["results"][0]["candidate_selection_completed"] is True

    replay_response = client.post(f"{EXPERIMENTS}/{record['id']}/replay")
    assert replay_response.status_code == 201, replay_response.text
    replay = replay_response.json()
    assert replay["parent_run_id"] == record["id"]
    assert replay["config"] == record["config"]
    assert replay["results"] == record["results"]
    assert replay["rca"]["candidates"] == rca["candidates"]
    assert replay["rca"]["relation_attributes"] == rca["relation_attributes"]
    fetched = client.get(f"{EXPERIMENTS}/{replay['id']}")
    assert fetched.status_code == 200 and fetched.json() == replay
    fetched_original = client.get(f"{EXPERIMENTS}/{record['id']}")
    assert fetched_original.status_code == 200
    assert fetched_original.json() == record
