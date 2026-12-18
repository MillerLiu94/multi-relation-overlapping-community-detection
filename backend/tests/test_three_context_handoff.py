"""三類別交接的完整／稀疏等價、反向涵蓋與輸入不完整判定。"""
import hashlib
import sys
from copy import deepcopy
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
from three_context_cases import (
    SELECTION_FULL, build_graph, build_handoff, community, person,
)
from app.relationship_analysis.multi_context import build_snapshot, run_first_round


@pytest.fixture(scope="module")
def snapshot():
    graph = build_graph()
    data = graph.serialize(format="turtle").encode("utf-8")
    return build_snapshot(graph, "threeContextRca", hashlib.sha256(data).hexdigest())


def test_complete_interpretation_and_sparse_handoff_are_equivalent(snapshot):
    sparse_handoff = build_handoff(snapshot["objects"], "sparse")
    dense_handoff = build_handoff(snapshot["objects"], "dense")
    sparse = run_first_round(snapshot, sparse_handoff, SELECTION_FULL)
    dense = run_first_round(snapshot, dense_handoff, SELECTION_FULL)
    assert sparse["status"] == dense["status"] == "complete"
    assert dense == sparse
    minimal = deepcopy(dense_handoff)
    for relation in minimal["relations"].values():
        for field in ("coverage", "absence_interpretation",
                      "source_scope", "target_scope"):
            relation["forward"].pop(field, None)
    interpreted = run_first_round(snapshot, minimal, SELECTION_FULL)
    assert interpreted["status"] == "complete"
    assert interpreted["round1"] == sparse["round1"]


def _explicit_reverse(handoff, version=None, source_scope=None):
    result = deepcopy(handoff)
    forward = result["relations"]["membership"]["forward"]
    reverse = {
        "version": version or forward["version"],
        "source_category": "communities", "target_category": "people",
        "source_scope": source_scope or forward["target_scope"],
        "target_scope": forward["source_scope"],
        "pairs": [[target, source] for source, target in forward["pairs"]],
    }
    result["relations"]["membership"]["reverse"] = reverse
    return result


def test_reverse_inherits_coverage_only_for_same_version_scope_transpose(snapshot):
    sparse = build_handoff(snapshot["objects"], "sparse")
    inherited = run_first_round(
        snapshot, _explicit_reverse(sparse), {"membership": ["reverse"]})
    assert inherited["status"] == "complete"
    assert inherited["selected_directions"][0]["transpose_inherited"] is True
    assert inherited["selected_directions"][0]["coverage_source"] == "transposed_forward"
    assert inherited["pair_versions"]["membership"]["reverse"]["version"] == (
        sparse["relations"]["membership"]["forward"]["version"])

    other_version = run_first_round(
        snapshot, _explicit_reverse(sparse, version="pairs-v1-other"),
        {"membership": ["reverse"]})
    assert other_version["status"] == "input_incomplete"
    assert other_version["round1"] is None
    assert other_version["candidates"] == []
    reason = other_version["diagnostics"]["insufficient_directions"][0]["reason"]
    assert "版本不同" in reason

    narrower = deepcopy(sparse["relations"]["membership"]["forward"]["target_scope"][:-1])
    narrowed = run_first_round(
        snapshot, _explicit_reverse(sparse, source_scope=narrower),
        {"membership": ["reverse"]})
    assert narrowed["status"] == "input_incomplete"
    missing = narrowed["diagnostics"]["insufficient_directions"][0]
    assert "物件範圍不同" in missing["reason"]
    assert missing["missing_source_objects"] == [
        sparse["relations"]["membership"]["forward"]["target_scope"][-1]]
    assert missing["unknown_pair_count"] > 0


def test_reverse_with_own_complete_coverage_uses_own_judgment(snapshot):
    sparse = build_handoff(snapshot["objects"], "sparse")
    handoff = _explicit_reverse(sparse, version="pairs-v1-reverse-owned")
    reverse = handoff["relations"]["membership"]["reverse"]
    reverse.update({"coverage": "complete", "absence_interpretation": 0,
                    "issues": []})
    result = run_first_round(snapshot, handoff, {"membership": ["reverse"]})
    assert result["status"] == "complete"
    assert result["selected_directions"][0]["transpose_inherited"] is False
    assert result["pair_versions"]["membership"]["reverse"]["version"] == (
        "pairs-v1-reverse-owned")


@pytest.mark.parametrize("mutation, expected", [
    ("drop_source_scope", "物件範圍"),
    ("drop_absence", "未列配對為 0"),
    ("unknown_coverage", "涵蓋狀態未知"),
    ("issue", "資料問題"),
])
def test_incomplete_selected_direction_stops_candidates_and_keeps_diagnostics(
        snapshot, mutation, expected):
    handoff = build_handoff(snapshot["objects"], "sparse")
    record = handoff["relations"]["membership"]["forward"]
    if mutation == "drop_source_scope":
        record.pop("source_scope")
    elif mutation == "drop_absence":
        record.pop("absence_interpretation")
    elif mutation == "unknown_coverage":
        record["coverage"] = "unknown"
    else:
        record["issues"] = [{"code": "partial", "affects": ["membership"]}]
    result = run_first_round(
        snapshot, handoff, {"membership": ["forward"]})
    assert result["status"] == "input_incomplete"
    assert result["status_label"] == "輸入不完整"
    assert result["scaling_completed"] is False
    assert result["candidate_selection_completed"] is False
    assert result["round1"] is None and result["candidates"] == []
    assert result["selected_directions"][0]["pair_version"]
    item = result["diagnostics"]["insufficient_directions"][0]
    assert item["direction_id"] == "membership:forward"
    assert expected in item["reason"]
    assert item["unknown_pair_count"] == len(item["unknown_pairs"]) > 0
    assert "輸入不完整" in result["reason"]


def test_missing_selected_direction_handoff_is_incomplete(snapshot):
    result = run_first_round(
        snapshot, {"relations": {}}, {"teaching": ["forward"]})
    assert result["status"] == "input_incomplete"
    assert result["diagnostics"]["affected_directions"] == ["teaching:forward"]
    assert "缺少" in result["diagnostics"]["insufficient_directions"][0]["reason"]


def test_explicit_zero_stays_confirmed_when_issue_affects_direction(snapshot):
    handoff = build_handoff(snapshot["objects"], "sparse")
    record = handoff["relations"]["membership"]["forward"]
    explicit_zero = [str(person("P")), str(community("Y"))]
    unlisted = [str(person("P")), str(community("Z"))]
    record["pairs"].append(explicit_zero + [0])
    record["issues"] = [{"code": "partial", "affects": ["membership"]}]
    result = run_first_round(snapshot, handoff, {"membership": ["forward"]})
    item = result["diagnostics"]["insufficient_directions"][0]
    assert explicit_zero not in item["unknown_pairs"]
    assert unlisted in item["unknown_pairs"]
