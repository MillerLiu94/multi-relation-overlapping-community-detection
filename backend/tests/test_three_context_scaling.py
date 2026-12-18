"""三類別第 1 輪同步縮放、欄位合併、來源與候選診斷。"""
import hashlib
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
from three_context_cases import SELECTION_FULL, build_graph, build_handoff
from app.relationship_analysis.multi_context import build_snapshot, run_first_round


def _short(uris):
    return [uri.rsplit("/", 1)[-1] for uri in uris]


@pytest.fixture(scope="module")
def snapshot():
    graph = build_graph()
    data = graph.serialize(format="turtle").encode("utf-8")
    return build_snapshot(graph, "threeContextRca", hashlib.sha256(data).hexdigest())


@pytest.fixture(scope="module")
def sparse_result(snapshot):
    return run_first_round(
        snapshot, build_handoff(snapshot["objects"], "sparse"), SELECTION_FULL)


def test_spec_round1_builds_pq_from_club_x_with_full_alias_sources(sparse_result):
    result = sparse_result
    assert result["status"] == "complete"
    assert result["scaling_completed"] is True
    assert result["candidate_selection_completed"] is True
    assert set(result["objects"]) == {"people", "courses", "communities"}
    assert result["initial_lattice_id"]
    assert result["inference_source"]["input_source"] == "fixed_rdf_snapshot"
    assert {row["direction_id"] for row in result["selected_directions"]} == {
        "enrollment:forward", "enrollment:reverse",
        "membership:forward", "membership:reverse"}
    assert result["pair_versions"]["membership"]["reverse"]["transpose_inherited"] is True

    people_concepts = result["round1"]["lattices"]["people"]["concepts"]
    pq = next(concept for concept in people_concepts
              if sorted(_short(concept["objects"])) == ["P", "Q"])
    assert pq["id"] is not None
    course_extents = {
        tuple(sorted(_short(concept["objects"])))
        for concept in result["round1"]["lattices"]["courses"]["concepts"]}
    assert ("A", "B") not in course_extents
    aliases = result["round1"]["aliases"]
    x_alias = next(alias for alias in aliases
                   if alias["relation_type"] == "membership"
                   and alias["direction"] == "forward"
                   and alias["source_category"] == "people"
                   and alias["target_category"] == "communities"
                   and _short(alias["target_extent"]) == ["X"])
    assert _short(x_alias["objects"]) == ["P", "Q"]
    assert {
        key.rsplit("/", 1)[-1]: _short_pairs(pairs)
        for key, pairs in x_alias["supporting_pairs_by_object"].items()
    } == {"P": [["P", "X"]], "Q": [["Q", "X"]]}
    assert x_alias["target_concept"]["intent"]
    assert x_alias["read_round"] == 0
    assert x_alias["target_lattice"]["round"] == 0

    for alias in aliases:
        target = result["initial_lattices"][alias["target_category"]]
        concept = next(item for item in target["concepts"]
                       if item["id"] == alias["target_concept"]["id"])
        assert alias["input_lattice_id"] == target["id"]
        assert alias["input_lattice_version"] == target["version"]
        assert sorted(concept["objects"]) == alias["target_extent"]
        assert list(concept["attributes"]) == alias["target_concept"]["intent"]
        assert sorted(alias["supporting_pairs_by_object"]) == alias["objects"]
        for obj, pairs in alias["supporting_pairs_by_object"].items():
            assert all(pair[0] == obj for pair in pairs)
            assert all(pair[1] in alias["target_extent"] for pair in pairs)
            assert pairs == [pair for pair in alias["supporting_pairs"]
                             if pair[0] == obj]
        assert result["round1"]["lattices"][alias["source_category"]][
            "input_lattice_version"] == result["initial_lattices"][
                alias["source_category"]]["version"]


def _short_pairs(pairs):
    return [[uri.rsplit("/", 1)[-1] for uri in pair] for pair in pairs]


def test_original_and_relational_columns_stay_separate_and_merge_aliases(sparse_result):
    result = sparse_result
    people_context = result["round1"]["contexts"]["people"]
    relational = people_context["relational_columns"]
    assert len({tuple(column["objects"]) for column in relational}) == len(relational)
    all_people = next(column for column in relational
                      if len(column["objects"]) == 5)
    assert {alias["relation_type"] for alias in all_people["aliases"]} == {
        "enrollment", "membership"}
    assert all(alias["direction"] == "forward" for alias in all_people["aliases"])
    assert {alias["target_category"] for alias in all_people["aliases"]} == {
        "courses", "communities"}
    assert not (set(people_context["original_columns"]) & {
        column["column_id"] for column in relational})

    courses = result["round1"]["contexts"]["courses"]
    original_index = courses["original_columns"].index("field:人工智慧")
    assert [row[original_index] for row in courses["original_values"]] == [1, 1, 1]
    relation_all = next(column for column in courses["relational_columns"]
                        if len(column["objects"]) == 3)
    assert relation_all["values"] == [1, 1, 1]
    assert relation_all["column_id"] not in courses["original_columns"]

    communities = result["round1"]["contexts"]["communities"]
    type_index = communities["original_columns"].index("type:研究團隊")
    assert [row[type_index] for row in communities["original_values"]] == [1, 0, 0]
    assert len(communities["relational_columns"]) == 3


def test_round1_marks_one_round_comparison_candidates_and_exclusions(snapshot, sparse_result):
    result = sparse_result
    assert result["candidates"] == []
    assert result["round1"]["candidates"] == []
    assert result["candidate_label"] == "一輪對照候選"
    assert result["round1"]["candidate_label"] == "一輪對照候選"
    excluded = {tuple(sorted(_short(row["extent"]))): row
                for row in result["round1"]["excluded_concepts"]}
    assert set(excluded) == {
        (), ("S",), ("P", "Q"), ("P", "Q", "R", "S", "T")}
    assert excluded[("P", "Q")]["exclusion_reason"] == "below_minimum_size"
    assert excluded[("P", "Q")]["relation_columns"]
    assert excluded[("P", "Q")]["source_aliases"]
    assert excluded[("P", "Q")]["supporting_pairs_by_alias"]
    assert excluded[("P", "Q", "R", "S", "T")]["exclusion_reason"] == "covers_all_people"
    assert all(row["eligible"] is False
               for row in result["round1"]["concept_diagnostics"])
    minimum_two = run_first_round(
        snapshot, build_handoff(snapshot["objects"], "sparse"),
        SELECTION_FULL, minimum_size=2)
    p2_candidates = [
        row for row in minimum_two["candidates"]
        if sorted(_short(row["extent"])) == ["P", "Q"]]
    assert len(p2_candidates) == 1
    assert p2_candidates[0]["candidate_label"] == "一輪對照候選"
    assert p2_candidates[0]["comparison_candidate"] is True
    assert ["P", "X"] in [
        [uri.rsplit("/", 1)[-1] for uri in pair]
        for pair in p2_candidates[0]["supporting_pairs"]]



