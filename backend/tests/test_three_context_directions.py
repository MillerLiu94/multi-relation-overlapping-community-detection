"""三類別關係方向的獨立選用與人物對稱關係展開。"""
import hashlib
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
from three_context_cases import (
    SELECTION_NO_MEMBERSHIP, build_graph, build_handoff, course, person,
)
from app.relationship_analysis.multi_context import build_snapshot, run_first_round


def _short(uris):
    return [uri.rsplit("/", 1)[-1] for uri in uris]


@pytest.fixture(scope="module")
def snapshot():
    graph = build_graph()
    data = graph.serialize(format="turtle").encode("utf-8")
    return build_snapshot(graph, "threeContextRca", hashlib.sha256(data).hexdigest())


def test_relation_directions_are_independent_and_can_disable_membership(snapshot):
    off = run_first_round(
        snapshot, build_handoff(snapshot["objects"], "sparse"),
        SELECTION_NO_MEMBERSHIP)
    assert off["status"] == "complete"
    assert all(alias["relation_type"] != "membership"
               for alias in off["round1"]["aliases"])
    assert all(sorted(_short(concept["objects"])) != ["P", "Q"]
               for concept in off["round1"]["lattices"]["people"]["concepts"])
    assert "membership" not in off["pair_versions"]
    assert off["candidates"] == []

    forward_only = run_first_round(
        snapshot, build_handoff(snapshot["objects"], "sparse"),
        {"enrollment": ["forward"]})
    assert all(alias["relation_type"] == "enrollment"
               and alias["direction"] == "forward"
               for alias in forward_only["round1"]["aliases"])
    assert forward_only["round1"]["contexts"]["courses"]["relational_columns"] == []
    reverse_only = run_first_round(
        snapshot, build_handoff(snapshot["objects"], "sparse"),
        {"enrollment": ["reverse"]})
    assert all(alias["direction"] == "reverse"
               for alias in reverse_only["round1"]["aliases"])
    assert reverse_only["round1"]["contexts"]["people"]["relational_columns"] == []


def test_teaching_directions_and_person_r3_symmetric_expansion(snapshot):
    teaching_handoff = {
        "relations": {"teaching": {
            "version": "pairs-v1-teaching",
            "source_category": "people", "target_category": "courses",
            "source_scope": snapshot["objects"]["people"],
            "target_scope": snapshot["objects"]["courses"],
            "coverage": "complete", "absence_interpretation": 0, "issues": [],
            "pairs": [[str(person("T")), str(course("C"))]],
        }}}
    teaching = run_first_round(
        snapshot, teaching_handoff, {"teaching": ["forward", "reverse"]})
    assert teaching["status"] == "complete"
    forward = next(alias for alias in teaching["round1"]["aliases"]
                   if alias["direction"] == "forward"
                   and _short(alias["objects"]) == ["T"])
    reverse = next(alias for alias in teaching["round1"]["aliases"]
                   if alias["direction"] == "reverse"
                   and _short(alias["objects"]) == ["C"])
    assert _short(forward["target_extent"]) == ["A", "B", "C"]
    assert forward["supporting_pairs_by_object"][str(person("T"))] == [
        [str(person("T")), str(course("C"))]]
    assert reverse["supporting_pairs_by_object"][str(course("C"))] == [
        [str(course("C")), str(person("T"))]]

    r3_handoff = {
        "relations": {"R3": {
            "version": "pairs-v1-r3",
            "scope": snapshot["objects"]["people"],
            "coverage": "complete", "absence_interpretation": 0, "issues": [],
            "pairs": [[str(person("P")), str(person("Q"))],
                      [str(person("S")), str(person("T"))]],
        }}}
    r3 = run_first_round(snapshot, r3_handoff, {"person_relations": ["R3"]})
    assert r3["status"] == "complete"
    assert r3["selected_directions"][0]["direction"] == "both"
    all_people_alias = next(
        alias for alias in r3["round1"]["aliases"]
        if _short(alias["objects"]) == ["P", "Q", "S", "T"])
    support = all_people_alias["supporting_pairs_by_object"]
    assert support[str(person("P"))] == [[str(person("P")), str(person("Q"))]]
    assert support[str(person("Q"))] == [[str(person("Q")), str(person("P"))]]
    s_target_alias = next(
        alias for alias in r3["round1"]["aliases"]
        if _short(alias["target_extent"]) == ["S"])
    assert _short(s_target_alias["objects"]) == ["T"]
    assert s_target_alias["supporting_pairs_by_object"][str(person("T"))] == [
        [str(person("T")), str(person("S"))]]
