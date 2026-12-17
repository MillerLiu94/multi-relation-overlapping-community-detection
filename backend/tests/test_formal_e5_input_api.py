"""HTTP contracts for complete, sparse, and supplementary formal E5 inputs."""
from copy import deepcopy

from tests.formal_e5_helpers import (
    DATASET, create_e5, e5_payload, five_graph, people, setup_study,
)


def candidate_sets(record):
    return {tuple(row["people"]) for row in record["rca"]["candidates"]}


def test_formal_e5_complete_five_person_case_finishes_one_round(monkeypatch, tmp_path):
    graph = five_graph(names={"P": "同名", "Q": "同名"})
    client, version = setup_study(monkeypatch, tmp_path, graph)
    record = create_e5(client, e5_payload(version))
    rca = record["rca"]
    assert record["formal_e5"] is True
    assert record["comparison_kind"] == "formal"
    assert record["config"]["formal_e5"] is True
    assert record["config"]["scope"] == "standard"
    assert rca["formal_e5"] is True
    assert rca["comparison_kind"] == "formal"
    assert rca["status"] == "complete"
    assert rca["complete"] is True
    assert rca["scaling_completed"] is True
    assert rca["candidate_selection_completed"] is True
    assert rca["rca_rounds"] == 1
    assert "已完成" in rca["status_label"]
    person = people()
    expected = {
        tuple(sorted(str(person[name]) for name in "PQR")),
        tuple(sorted(str(person[name]) for name in "PQRS")),
    }
    assert candidate_sets(record) == expected
    assert record["results"][0]["status"] == "complete"
    assert record["results"][0]["selected_types"] == ["R1", "R2", "R3", "R4"]
    assert record["results"][0]["candidate_selection_completed"] is True
    assert record["results"][0]["scaling_completed"] is True


def test_partial_type_e5_is_supplementary_not_formal(monkeypatch, tmp_path):
    client, version = setup_study(monkeypatch, tmp_path, five_graph())
    record = create_e5(client, e5_payload(
        version, selected_types=["R1", "R2", "R3"]))
    assert record["formal_e5"] is False
    assert record["comparison_kind"] == "supplementary"
    assert record["config"]["formal_e5"] is False
    assert record["config"]["scope"] == "narrowed"
    assert record["config"]["selected_types"] == ["R1", "R2", "R3"]
    assert record["rca"]["selected_types"] == ["R1", "R2", "R3"]
    assert record["rca"]["formal_e5"] is False
    assert record["rca"]["comparison_kind"] == "supplementary"
    assert record["rca"]["status"] == "complete"
    assert record["results"][0]["selected_types"] == ["R1", "R2", "R3"]
    assert [row["e4_threshold"] for row in record["results"]] == [0.5]


def test_dense_and_sparse_handoff_share_candidates_and_diagnostics(monkeypatch, tmp_path):
    client, version = setup_study(monkeypatch, tmp_path, five_graph())
    baseline = create_e5(client, e5_payload(version))
    analysis = client.get(
        DATASET + "/relationship-analysis", params={"data_version": version}).json()
    dense = create_e5(client, e5_payload(version, analysis_export=deepcopy(analysis)))
    sparse_handoff = client.post("/api/relationship-analysis/rca-input", json={
        "analysis_export": analysis, "selected_types": ["R1", "R2", "R3", "R4"],
    }).json()
    assert sparse_handoff["coverage"]["R4"] == "complete"
    assert sparse_handoff["source_analysis"]["rule_version"]
    sparse = create_e5(client, e5_payload(version, handoff=sparse_handoff))
    for record in (dense, sparse):
        assert record["rca"]["status"] == "complete"
        assert record["rca"]["candidates"] == baseline["rca"]["candidates"]
        assert record["rca"]["excluded_concepts"] == baseline["rca"]["excluded_concepts"]
        assert record["rca"]["relation_attributes"] == baseline["rca"]["relation_attributes"]
        assert record["results"][0]["communities"] == baseline["results"][0]["communities"]


def test_complete_input_without_candidates_is_a_successful_empty_result(
        monkeypatch, tmp_path):
    graph = five_graph(
        shared_attribute=False, relations=False,
        names={"P": "同名", "Q": "同名"})
    client, version = setup_study(monkeypatch, tmp_path, graph)
    record = create_e5(client, e5_payload(version))
    rca = record["rca"]
    assert record["formal_e5"] is True
    assert rca["status"] == "complete"
    assert rca["complete"] is True
    assert rca["scaling_completed"] is True
    assert rca["candidate_selection_completed"] is True
    assert rca["candidates"] == []
    assert rca["status_label"] == "一輪縮放與候選選取已完成"
    identity_people = rca["binary_relations"]["people"]
    assert len(identity_people) == len(set(identity_people)) == 5
    assert len({str(people()[name]) for name in "PQ"}) == 2
    result = record["results"][0]
    assert result["status"] == "complete"
    assert result["communities"] == []
    assert result["candidate_communities"] == []
    assert result["overlapping_members"] == []
    assert result["candidate_selection_completed"] is True
