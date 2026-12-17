"""正式 E5 輸入不完整紀錄的 HTTP 契約。"""
import json

from rdflib import URIRef

from app.generation.vocabulary import EX
from tests.formal_e5_helpers import (
    DATASET, EXPERIMENTS, create_e5, e5_payload, five_graph, setup_study,
)


def assert_incomplete(record, expected_types):
    rca = record["rca"]
    assert rca["status"] == "input_incomplete"
    assert rca["complete"] is False
    assert rca["scaling_completed"] is False
    assert rca["candidate_selection_completed"] is False
    assert rca["candidates"] == []
    assert rca["scaled_concepts"] == []
    assert rca["affected_types"] == expected_types
    assert "輸入不完整" in json.dumps(record, ensure_ascii=False)
    result = record["results"][0]
    assert result["status"] == "input_incomplete"
    assert result["communities"] is None
    assert result["candidate_selection_completed"] is False
    return rca


def test_r4_not_generated_marks_input_incomplete_and_stops_candidates(monkeypatch, tmp_path):
    metadata = {"generation_status": {
        "friends": "generated", "blood": "not_generated"}}
    client, version = setup_study(
        monkeypatch, tmp_path, five_graph(), metadata=metadata)
    record = create_e5(client, e5_payload(version))
    rca = assert_incomplete(record, ["R4"])
    entry = rca["insufficient_types"][0]
    assert entry["type"] == "R4"
    assert entry["coverage"] == "not_generated"
    assert "尚未生成" in entry["reason"]
    assert entry["unknown_pair_count"] > 0
    assert any(item["type"] == "R4" for item in rca["unknown_interpretations"])
    unknown = rca["unknown_interpretations"][0]
    assert unknown["interpretation"] == "unknown"
    assert len(unknown["people"]) == 2
    assert "尚未生成" in rca["reason"]


def test_sparse_handoff_without_absence_semantics_is_incomplete(monkeypatch, tmp_path):
    client, version = setup_study(monkeypatch, tmp_path, five_graph())
    analysis = client.get(
        DATASET + "/relationship-analysis", params={"data_version": version}).json()
    handoff = {
        "dataset_id": analysis["dataset_id"],
        "data_version": analysis["data_version"],
        "coverage": {"R1": "complete", "R2": "complete", "R3": "complete"},
        "absence_interpretation": {"R1": 0, "R2": 0, "R3": 0},
        "issues": [],
        "binary_relations": {
            "people": analysis["binary_relations"]["people"],
            "pairs": analysis["binary_relations"]["pairs"],
            "symmetric": True,
            "absence_interpretation": {"R1": 0, "R2": 0, "R3": 0},
        },
    }
    record = create_e5(client, e5_payload(version, handoff=handoff))
    rca = assert_incomplete(record, ["R4"])
    entry = rca["insufficient_types"][0]
    assert entry["type"] == "R4"
    assert "缺少可確認的缺席語意" in entry["reason"]
    assert "缺少可確認的缺席語意" in rca["reason"]


def test_explicit_unknown_interpretation_stays_unknown(monkeypatch, tmp_path):
    client, version = setup_study(monkeypatch, tmp_path, five_graph())
    analysis = client.get(
        DATASET + "/relationship-analysis", params={"data_version": version}).json()
    analysis["absence_interpretation"]["R4"] = "unknown"
    analysis["binary_relations"]["absence_interpretation"]["R4"] = "unknown"
    record = create_e5(client, e5_payload(version, analysis_export=analysis))
    rca = assert_incomplete(record, ["R4"])
    entry = rca["insufficient_types"][0]
    assert "未知" in entry["reason"]
    assert entry["absence_interpretation"] == "unknown"


def test_data_issue_affecting_interpretation_is_incomplete(monkeypatch, tmp_path):
    def add_unknown_relation(graph, person):
        graph.add((person["P"], EX.kinOf, person["Q"]))

    graph = five_graph(extra=add_unknown_relation)
    client, version = setup_study(monkeypatch, tmp_path, graph)
    record = create_e5(client, e5_payload(version))
    rca = assert_incomplete(record, ["R1", "R2", "R3", "R4"])
    assert all("資料問題" in entry["reason"] for entry in rca["insufficient_types"])
    assert any(issue["code"] == "unknown_relationship_scope"
               for issue in rca["issues"])
    assert all(entry["issues"] for entry in rca["insufficient_types"])
    assert all(entry["unknown_pair_count"] > 0
               for entry in rca["insufficient_types"])


def test_supplied_handoff_with_affecting_issue_is_incomplete(monkeypatch, tmp_path):
    client, version = setup_study(monkeypatch, tmp_path, five_graph())
    analysis = client.get(
        DATASET + "/relationship-analysis", params={"data_version": version}).json()
    analysis["issues"] = [{
        "code": "invalid_endpoint",
        "message": "排除端點不符的事實。",
        "affects": ["R2"],
        "subject": str(URIRef("https://example.org/rca-five/P")),
        "predicate": str(URIRef("https://example.org/rca-five/course")),
        "object": str(URIRef("https://example.org/rca-five/Q")),
    }]
    record = create_e5(client, e5_payload(version, analysis_export=analysis))
    rca = assert_incomplete(record, ["R2"])
    assert rca["issues"][0]["code"] == "invalid_endpoint"
    assert "資料問題" in rca["insufficient_types"][0]["reason"]


def test_mismatched_source_version_is_rejected_without_saving_e4(monkeypatch, tmp_path):
    client, version = setup_study(monkeypatch, tmp_path, five_graph())
    analysis = client.get(
        DATASET + "/relationship-analysis", params={"data_version": version}).json()
    analysis["rule_version"] = "other-rule"
    response = client.post(EXPERIMENTS, json=e5_payload(
        version, analysis_export=analysis))
    assert response.status_code == 422, response.text
    assert "rule_version" in response.json()["detail"]
    directory = tmp_path / "community-experiments" / "study"
    assert not directory.exists() or not list(directory.glob("*.json"))


def test_boolean_false_absence_is_not_treated_as_zero(monkeypatch, tmp_path):
    client, version = setup_study(monkeypatch, tmp_path, five_graph())
    analysis = client.get(
        DATASET + "/relationship-analysis", params={"data_version": version}).json()
    analysis["absence_interpretation"]["R4"] = False
    analysis["binary_relations"]["absence_interpretation"]["R4"] = False
    record = create_e5(client, e5_payload(version, analysis_export=analysis))
    rca = assert_incomplete(record, ["R4"])
    assert rca["insufficient_types"][0]["absence_interpretation"] == "unknown"


def test_handoff_without_coverage_or_issue_record_is_incomplete(monkeypatch, tmp_path):
    client, version = setup_study(monkeypatch, tmp_path, five_graph())
    for field in ("coverage", "issues"):
        analysis = client.get(
            DATASET + "/relationship-analysis",
            params={"data_version": version}).json()
        analysis.pop(field)
        record = create_e5(client, e5_payload(version, analysis_export=analysis))
        rca = assert_incomplete(record, ["R1", "R2", "R3", "R4"])
        assert all("未列配對維持未知" in entry["reason"]
                   for entry in rca["insufficient_types"])
