"""第 1 輪與固定點概念格、候選與證據差異的引擎驗收。"""
from app.relationship_analysis.multi_context.comparison_candidates import (
    compare_round_candidates,
)
from .three_context_rounds_helpers import (
    SELECTION_FULL, build_handoff, has_extent, names, run_rounds, short, three,
)

PERSON = "https://example.org/person/"
COURSE = "https://example.org/course/"


def _candidate(members, concept_id, intent, aliases, pairs, label):
    return {
        "concept_id": concept_id,
        "extent": list(members), "people": list(members),
        "intent": list(intent), "source_aliases": list(aliases),
        "supporting_pairs_by_alias": pairs, "candidate_label": label,
    }


def test_round_comparison_uses_shared_basis_and_outputs_sides(three):
    snapshot, handoff = three
    result = run_rounds(
        snapshot, handoff, SELECTION_FULL, minimum_size=3, max_rounds=5)
    comparison = result["round_comparison"]
    assert comparison["status"] == "comparable"
    assert comparison["status_label"] == "可比較"
    assert comparison["comparable"] is True
    basis = comparison["basis"]
    for field in (
            "dataset_id", "data_version", "objects", "initial_lattice_id",
            "initial_lattices", "selected_directions", "pair_versions",
            "candidate_rule", "minimum_size"):
        assert basis[field] == result[field]
    round1 = comparison["round1"]
    fixed = comparison["fixed_point"]
    assert round1["round"] == 1
    assert round1["candidate_label"] == "一輪對照候選"
    assert round1["lattices"] == result["round1"]["lattices"]
    assert round1["candidates"] == result["round1"]["candidates"]
    assert set(round1["lattices"]) == {"people", "courses", "communities"}
    first_record = result["rounds"][0]
    assert round1["sources"] == {
        "contexts": first_record["contexts"],
        "aliases": first_record["aliases"],
    }
    assert fixed["round"] == 5
    assert fixed["status"] == "fixed_point"
    assert fixed["status_label"] == "已達固定點"
    assert fixed["candidate_label"] == "固定點候選"
    assert fixed["lattices"] == result["fixed_point"]["lattices"]
    assert fixed["candidates"] == result["fixed_point"]["candidates"]
    final_record = result["rounds"][4]
    assert fixed["sources"] == {
        "contexts": final_record["contexts"],
        "aliases": final_record["aliases"],
    }
    diff = comparison["candidates"]
    assert diff["status"] == "changed"
    assert diff["status_label"] == "有差異"
    assert len(diff["added"]) == 1
    assert diff["removed"] == []
    assert diff["same_members"] == []
    added = diff["added"][0]
    assert names(added["people"]) == ("P", "Q", "R")
    assert added["candidate_label"] == "固定點候選"
    assert diff["counts"] == {
        "round1_candidates": 0,
        "fixed_point_candidates": 1,
        "added": 1,
        "removed": 0,
        "same_members": 0,
        "same_members_evidence_changed": 0,
    }


def test_candidate_comparison_uses_uri_sets_and_reports_evidence_changes():
    p, q, r = (PERSON + name for name in "PQR")
    a, b, c = (COURSE + name for name in "ABC")
    round1 = [_candidate(
        [r, p, q], 9, ["orig", "drop"], ["alias-a", "alias-drop"],
        {
            "alias-a": {p: [[p, a]], q: [[q, a]]},
            "alias-drop": {r: [[r, c]]},
        }, "一輪對照候選")]
    fixed = [_candidate(
        [p, q, r], 1, ["orig", "alias-new"], ["alias-a", "alias-new"],
        {
            "alias-a": {p: [[p, a], [p, b]], q: [[q, a]], r: [[r, a]]},
            "alias-new": {r: [[r, c]]},
        }, "固定點候選")]
    diff = compare_round_candidates(round1, fixed)
    assert diff["added"] == [] and diff["removed"] == []
    assert diff["status"] == "changed" and diff["status_label"] == "有差異"
    entry = diff["same_members"][0]
    assert entry["people"] == [p, q, r]
    assert entry["members_same"] is True
    assert entry["evidence_changed"] is True
    assert entry["intent"] == {
        "round1": ["drop", "orig"], "fixed_point": ["alias-new", "orig"],
        "added": ["alias-new"], "removed": ["drop"],
        "unchanged": ["orig"], "changed": True,
    }
    assert entry["source_aliases"] == {
        "round1": ["alias-a", "alias-drop"],
        "fixed_point": ["alias-a", "alias-new"],
        "added": ["alias-new"], "removed": ["alias-drop"],
        "unchanged": ["alias-a"], "changed": True,
    }
    pair_changes = entry["supporting_pairs_by_alias"]
    assert pair_changes["alias-a"] == {
        "round1": {p: [[p, a]], q: [[q, a]]},
        "fixed_point": {
            p: [[p, a], [p, b]], q: [[q, a]], r: [[r, a]]},
        "added": [[p, b], [r, a]], "removed": [], "changed": True,
        "round1_present": True, "fixed_point_present": True,
    }
    assert pair_changes["alias-drop"]["removed"] == [[r, c]]
    assert pair_changes["alias-drop"]["changed"] is True
    assert pair_changes["alias-new"]["added"] == [[r, c]]
    assert pair_changes["alias-new"]["changed"] is True
    assert entry["supporting_pairs"]["added"] == [[p, b], [r, a]]
    assert entry["supporting_pairs"]["removed"] == []
    assert diff["counts"]["same_members_evidence_changed"] == 1


def test_candidate_comparison_identifies_added_and_removed_by_uri_set():
    p, q, r = (PERSON + name for name in "PQR")
    r1 = [_candidate(
        [q, p], 8, ["x"], ["a"], {}, "一輪對照候選")]
    fp = [_candidate(
        [r, p], 2, ["y"], ["b"], {}, "固定點候選")]
    diff = compare_round_candidates(r1, fp)
    assert names(diff["added"][0]["people"]) == ("P", "R")
    assert names(diff["removed"][0]["people"]) == ("P", "Q")
    assert diff["same_members"] == []
    assert diff["status"] == "changed"


def test_limit_reached_comparison_is_not_comparable_and_attaches_diagnostics(three):
    snapshot, handoff = three
    result = run_rounds(
        snapshot, handoff, SELECTION_FULL, minimum_size=3, max_rounds=4)
    comparison = result["round_comparison"]
    assert comparison["status"] == "not_comparable"
    assert comparison["status_label"] == "不可比較"
    assert comparison["comparable"] is False
    assert comparison["fixed_point"]["status"] == "limit_reached"
    assert comparison["fixed_point"]["status_label"] == "未達固定點"
    assert comparison["fixed_point"]["lattices"] is None
    assert comparison["fixed_point"]["candidates"] == []
    assert comparison["round1"]["candidates"] == result["round1"]["candidates"] == []
    diff = comparison["candidates"]
    assert diff["status"] == "not_comparable"
    assert diff["status_label"] == "不可比較"
    assert diff["added"] == diff["removed"] == diff["same_members"] == []
    diag = comparison["diagnostics"]
    assert diag["status"] == "limit_reached"
    assert diag["status_label"] == "未達固定點"
    assert diag["source_path"] == "rounds" and diag["rounds_executed"] == 4
    assert [row["round"] for row in diag["rounds"]] == [1, 2, 3, 4]
    for row, record in zip(diag["rounds"], result["rounds"]):
        comparison_with_previous = record["comparison_with_previous"]
        assert row["result_path"] == f"rounds/{record['round'] - 1}"
        assert row["lattice_versions"] == record["lattice_versions"]
        assert row["same_lattices"] == comparison_with_previous["same_lattices"]
        assert row["same_relational_columns"] == (
            comparison_with_previous["same_relational_columns"])
        assert row["fixed_point_detected"] == record["fixed_point_detected"]
        assert row["new_alias_ids"] == record["new_alias_ids"]
        assert row["new_column_ids"] == record["new_column_ids"]
    retained = run_rounds(
        snapshot, handoff, SELECTION_FULL, minimum_size=2, max_rounds=1)
    assert retained["status"] == "limit_reached"
    assert retained["round1"]["candidates"]
    assert retained["round_comparison"]["round1"]["candidates"] == (
        retained["round1"]["candidates"])
    assert retained["round_comparison"]["candidates"]["status_label"] == "不可比較"


def test_incomplete_input_comparison_marks_not_comparable(three):
    snapshot, _ = three
    result = run_rounds(
        snapshot, build_handoff(snapshot["objects"], "incomplete"),
        SELECTION_FULL, max_rounds=5)
    comparison = result["round_comparison"]
    assert comparison["status"] == "not_comparable"
    assert comparison["status_label"] == "不可比較"
    assert comparison["fixed_point"]["status_label"] == "輸入不完整"
    assert comparison["round1"]["candidates"] == []
    assert comparison["candidates"]["status_label"] == "不可比較"
    assert comparison["diagnostics"]["rounds"] == []
    assert comparison["diagnostics"]["rounds_executed"] == 0
