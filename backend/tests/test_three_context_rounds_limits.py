"""兩類別收斂、四輪上限、關閉社團與輸入不完整的多輪引擎驗收。"""
import hashlib
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
from three_context_cases import (
    SELECTION_FULL, SELECTION_NO_MEMBERSHIP, build_graph, build_handoff,
)
from two_category_cases import (
    SELECTION_TWO_CATEGORY, build_two_category_graph,
    build_two_category_handoff,
)
from app.relationship_analysis.multi_context import (
    build_snapshot, run_first_round, run_rounds,
)


def _snapshot(graph, dataset_id):
    data = graph.serialize(format="turtle").encode("utf-8")
    return build_snapshot(graph, dataset_id, hashlib.sha256(data).hexdigest())


@pytest.fixture(scope="module")
def three():
    snapshot = _snapshot(build_graph(), "threeContextRca")
    return snapshot, build_handoff(snapshot["objects"], "sparse")


@pytest.fixture(scope="module")
def two():
    snapshot = _snapshot(build_two_category_graph(), "twoCategoryRca")
    return snapshot, build_two_category_handoff(snapshot["objects"])


def test_two_category_converges_round_four_and_fifth_probe_is_stable(two):
    snapshot, handoff = two
    result = run_rounds(
        snapshot, handoff, SELECTION_TWO_CATEGORY, minimum_size=3, max_rounds=4)
    assert result["status"] == "fixed_point"
    assert result["fixed_point_round"] == 4 and result["rounds_executed"] == 4
    rounds = result["rounds"]
    assert rounds[3]["comparison_with_previous"] == {
        "same_lattices": True, "same_relational_columns": True}
    assert rounds[3]["new_aliases"]
    assert all(alias["first_round"] == 4 for alias in rounds[3]["new_aliases"])
    probe = run_rounds(
        snapshot, handoff, SELECTION_TWO_CATEGORY, minimum_size=3,
        max_rounds=5, stop_on_fixed_point=False)
    assert probe["fixed_point_round"] == 4
    assert len(probe["rounds"]) == 5
    assert probe["rounds"][4]["round"] == 5
    assert probe["rounds"][4]["comparison_with_previous"] == {
        "same_lattices": True, "same_relational_columns": True}
    for category in probe["objects"]:
        assert {
            (tuple(sorted(concept["objects"])),
             tuple(sorted(concept["attributes"])))
            for concept in probe["rounds"][4]["lattices"][category]["concepts"]
        } == {
            (tuple(sorted(concept["objects"])),
             tuple(sorted(concept["attributes"])))
            for concept in probe["rounds"][3]["lattices"][category]["concepts"]
        }
        assert [
            (column["column_id"], column["objects"], column["values"])
            for column in probe["rounds"][4]["contexts"][category]["relational_columns"]
        ] == [
            (column["column_id"], column["objects"], column["values"])
            for column in probe["rounds"][3]["contexts"][category]["relational_columns"]
        ]


def test_two_category_first_round_snapshot_supports_present_categories_only(two):
    snapshot, handoff = two
    result = run_first_round(snapshot, handoff, SELECTION_TWO_CATEGORY)
    assert result["status"] == "complete"
    assert set(result["round1"]["lattices"]) == {"people", "courses"}
    assert set(result["round1"]["input_lattice_versions"]) == {"people", "courses"}
    assert result["candidates"] == []


def test_limit_four_is_not_converged_and_produces_no_fixed_point_candidates(three):
    snapshot, handoff = three
    result = run_rounds(
        snapshot, handoff, SELECTION_FULL, minimum_size=3, max_rounds=4)
    assert result["status"] == "limit_reached"
    assert result["status_label"] == "未達固定點"
    assert result["max_rounds"] == 4 and result["rounds_executed"] == 4
    assert len(result["rounds"]) == 4
    assert result["round1"]["candidates"] == []
    assert result["round1"]["candidate_label"] == "一輪對照候選"
    assert result["rounds"][3]["fixed_point_detected"] is False
    assert result["fixed_point_reached"] is False
    assert result["fixed_point_round"] is None
    assert result["fixed_point"]["reached"] is False
    assert result["fixed_point"]["round"] is None
    assert result["fixed_point"]["candidates"] == []
    assert result["fixed_point"]["lattices"] is None
    assert result["candidates"] == []
    assert result["round1"]["excluded_concepts"]


def test_membership_off_converges_without_membership_or_qualified_candidates(three):
    snapshot, handoff = three
    result = run_rounds(
        snapshot, handoff, SELECTION_NO_MEMBERSHIP, minimum_size=3, max_rounds=5)
    assert result["status"] == "fixed_point"
    assert result["fixed_point_reached"] is True
    assert result["candidates"] == []
    assert result["fixed_point"]["candidates"] == []
    assert result["round1"]["candidates"] == []
    assert all(alias["relation_type"] != "membership"
               for record in result["rounds"]
               for alias in record["aliases"])


def test_incomplete_input_and_limits_are_validated(three):
    snapshot, _ = three
    incomplete = run_rounds(
        snapshot, build_handoff(snapshot["objects"], "incomplete"),
        SELECTION_FULL, max_rounds=5)
    assert incomplete["status"] == "input_incomplete"
    assert incomplete["status_label"] == "輸入不完整"
    assert incomplete["max_rounds"] == 5
    assert incomplete["rounds_executed"] == 0 and incomplete["rounds"] == []
    assert incomplete["round1"] is None
    assert incomplete["fixed_point"]["reached"] is False
    assert incomplete["fixed_point"]["status"] == "input_incomplete"
    assert incomplete["fixed_point"]["candidates"] == []
    assert incomplete["candidates"] == []
    with pytest.raises(ValueError):
        run_rounds(snapshot, build_handoff(snapshot["objects"], "sparse"),
                   SELECTION_FULL, max_rounds=0)


def test_sparse_and_dense_handoffs_produce_identical_multi_round_results(three):
    snapshot, _ = three
    sparse = run_rounds(
        snapshot, build_handoff(snapshot["objects"], "sparse"),
        SELECTION_FULL, max_rounds=5)
    dense = run_rounds(
        snapshot, build_handoff(snapshot["objects"], "dense"),
        SELECTION_FULL, max_rounds=5)
    assert dense == sparse
