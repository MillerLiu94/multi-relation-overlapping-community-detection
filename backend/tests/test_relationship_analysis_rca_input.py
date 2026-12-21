"""RCA handoff selects only types with complete zero interpretation."""
import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def export():
    alice, bob, isolated = "https://example.org/Alice", "https://example.org/Bob", "urn:person:Solo"
    return {
        "dataset_id": "study",
        "data_version": "snapshot-1",
        "coverage": {"R1": "complete", "R2": "complete", "R3": "not_generated", "R4": "complete"},
        "absence_interpretation": {"R1": 0, "R2": "unknown", "R3": "unknown", "R4": 0},
        "issues": [{"code": "invalid_endpoint", "affects": ["R2"]}],
        "binary_relations": {
            "people": [alice, bob, isolated],
            "pairs": {"R1": [[alice, bob]], "R2": [[alice, bob]], "R3": [], "R4": []},
            "symmetric": True,
            "absence_interpretation": {"R1": 0, "R2": "unknown", "R3": "unknown", "R4": 0},
        },
    }


def post(export, selected):
    return TestClient(create_app()).post("/api/relationship-analysis/rca-input", json={
        "analysis_export": export, "selected_types": selected,
    })


def test_single_usable_type_preserves_people_and_symmetric_pair(export):
    response = post(export, ["R1"])
    assert response.status_code == 200
    handoff = response.json()
    assert handoff["selected_types"] == handoff["used_types"] == ["R1"]
    assert handoff["insufficient_types"] == []
    assert handoff["binary_relations"] == {
        "people": export["binary_relations"]["people"],
        "pairs": {"R1": export["binary_relations"]["pairs"]["R1"]},
        "symmetric": True,
        "absence_interpretation": {"R1": 0},
    }
    pair = handoff["binary_relations"]["pairs"]["R1"][0]
    assert [pair, pair[::-1]] == [
        ["https://example.org/Alice", "https://example.org/Bob"],
        ["https://example.org/Bob", "https://example.org/Alice"],
    ]


def test_mixed_selection_keeps_insufficient_type_pairs_and_reason(export):
    handoff = post(export, ["R1", "R2", "R3"]).json()
    assert handoff["used_types"] == ["R1"]
    assert [item["type"] for item in handoff["insufficient_types"]] == ["R2", "R3"]
    assert "資料問題" in handoff["insufficient_types"][0]["reason"]
    assert "尚未生成" in handoff["insufficient_types"][1]["reason"]
    assert handoff["binary_relations"]["pairs"]["R2"] == export["binary_relations"]["pairs"]["R2"]
    assert handoff["binary_relations"]["absence_interpretation"]["R2"] == "unknown"


def test_legacy_export_infers_zero_only_from_complete_unaffected_type(export):
    export.pop("absence_interpretation")
    export["binary_relations"].pop("absence_interpretation")
    handoff = post(export, ["R1", "R2", "R3", "R4"]).json()
    assert handoff["used_types"] == ["R1", "R4"]
    assert [item["type"] for item in handoff["insufficient_types"]] == ["R2", "R3"]
    assert handoff["binary_relations"]["absence_interpretation"] == {
        "R1": 0, "R2": "unknown", "R3": "unknown", "R4": 0,
    }


@pytest.mark.parametrize("selected", [[], ["R5"]])
def test_rejects_empty_or_unknown_type_selection(export, selected):
    assert post(export, selected).status_code == 422


def test_legacy_export_without_coverage_keeps_absence_unknown(export):
    export.pop("coverage")
    export.pop("absence_interpretation")
    export["binary_relations"].pop("absence_interpretation")
    handoff = post(export, ["R1"]).json()
    assert handoff["used_types"] == []
    assert handoff["binary_relations"]["absence_interpretation"]["R1"] == "unknown"
    assert "缺少可確認" in handoff["insufficient_types"][0]["reason"]
