"""三類別多輪同步縮放、固定點、輪數上限與兩類別收斂引擎驗收。"""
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
from app.relationship_analysis.multi_context.round_contexts import (
    columns_signature, lattice_signature,
)


def _short(uri):
    return uri.rsplit("/", 1)[-1]


def _names(uris):
    return tuple(sorted(_short(uri) for uri in uris))


def _snapshot(graph, dataset_id):
    data = graph.serialize(format="turtle").encode("utf-8")
    return build_snapshot(graph, dataset_id, hashlib.sha256(data).hexdigest())


def _has_extent(lattice, names):
    return any(_names(concept["objects"]) == tuple(sorted(names))
               for concept in lattice["concepts"])


@pytest.fixture(scope="module")
def three():
    snapshot = _snapshot(build_graph(), "threeContextRca")
    return snapshot, build_handoff(snapshot["objects"], "sparse")


@pytest.fixture(scope="module")
def two():
    snapshot = _snapshot(build_two_category_graph(), "twoCategoryRca")
    return snapshot, build_two_category_handoff(snapshot["objects"])


def test_three_context_converges_to_round_five_with_unique_pqr_candidate(three):
    snapshot, handoff = three
    result = run_rounds(
        snapshot, handoff, SELECTION_FULL, minimum_size=3, max_rounds=5)
    assert result["status"] == "fixed_point"
    assert result["status_label"] == "已達固定點"
    assert result["max_rounds"] == 5 and result["rounds_executed"] == 5
    assert result["fixed_point_round"] == 5
    assert result["round1"]["candidates"] == []
    assert result["round1"]["candidate_label"] == "一輪對照候選"
    rounds = result["rounds"]
    assert _has_extent(rounds[1]["lattices"]["courses"], ("A", "B"))
    assert _has_extent(rounds[2]["lattices"]["people"], ("P", "Q", "R"))
    assert _has_extent(rounds[3]["lattices"]["communities"], ("X", "Y"))
    assert rounds[3]["fixed_point_detected"] is False
    assert rounds[4]["fixed_point_detected"] is True
    stop = result["fixed_point"]
    assert stop["reached"] is True and stop["round"] == 5
    assert set(stop["lattices"]) == {"people", "courses", "communities"}
    assert stop["excluded_concepts"]
    assert any(row["exclusion_reason"] == "covers_all_people"
               for row in stop["excluded_concepts"])
    new_alias = next(alias for alias in stop["new_aliases"]
                     if alias["relation_type"] == "membership"
                     and alias["direction"] == "forward"
                     and _names(alias["target_extent"]) == ("X", "Y"))
    assert _names(new_alias["objects"]) == ("P", "Q", "R")
    assert {
        _short(obj): [tuple(sorted(_short(uri) for uri in pair)) for pair in pairs]
        for obj, pairs in new_alias["supporting_pairs_by_object"].items()
    } == {"P": [("P", "X")], "Q": [("Q", "X")], "R": [("R", "Y")]}
    assert stop["candidates"] == result["candidates"]
    assert len(stop["candidates"]) == 1
    candidate = stop["candidates"][0]
    assert candidate["candidate_label"] == "固定點候選"
    assert candidate["fixed_point_candidate"] is True
    assert _names(candidate["extent"]) == ("P", "Q", "R")
    pairs = {
        _short(obj): {tuple(sorted(_short(uri) for uri in pair))
                      for per_object in candidate["supporting_pairs_by_alias"].values()
                      for pair in per_object.get(obj, [])}
        for obj in candidate["extent"]
    }
    assert {("A", "P"), ("P", "X")} <= pairs["P"]
    assert {("B", "Q"), ("Q", "X")} <= pairs["Q"]
    assert {("B", "R"), ("R", "Y")} <= pairs["R"]


def test_each_round_saves_versions_columns_aliases_support_and_concept_refs(three):
    snapshot, handoff = three
    result = run_rounds(snapshot, handoff, SELECTION_FULL, max_rounds=5)
    previous_versions = {
        category: lattice["version"]
        for category, lattice in result["initial_lattices"].items()}
    previous_lattices = result["initial_lattices"]
    for index, record in enumerate(result["rounds"], start=1):
        assert record["round"] == index
        assert record["input_round"] == index - 1
        assert record["input_lattice_versions"] == previous_versions
        assert set(record["lattice_versions"]) == {"people", "courses", "communities"}
        assert set(record["new_columns"]) == set(record["contexts"])
        assert set(record["new_column_ids"]) == set(record["contexts"])
        for category, context in record["contexts"].items():
            original = set(context["original_columns"])
            relational = context["relational_columns"]
            assert not (original & {column["column_id"] for column in relational})
            object_sets = [tuple(column["objects"]) for column in relational]
            assert len(object_sets) == len(set(object_sets))
            assert record["new_column_ids"][category] == [
                column["column_id"] for column in record["new_columns"][category]]
        for reading in record["alias_readings"]:
            target = reading["target_lattice"]
            previous = previous_lattices[target["category"]]
            assert reading["input_lattice_id"] == previous["id"]
            assert reading["input_lattice_version"] == previous["version"]
            concept = next(item for item in previous["concepts"]
                           if item["id"] == reading["target_concept"]["id"])
            assert sorted(concept["objects"]) == reading["target_concept"]["extent"]
            assert list(concept["attributes"]) == reading["target_concept"]["intent"]
            assert reading["objects"] == sorted(
                reading["supporting_pairs_by_object"])
        for alias in record["aliases"]:
            assert alias["readings"]
            assert alias["target_concept"]["id"] is not None
            assert set(alias["supporting_pairs_by_object"]) == set(alias["objects"])
        if index == 1:
            zero_alias = next(alias for alias in record["aliases"]
                              if alias["objects"] == [])
            assert zero_alias["supporting_pairs_by_object"] == {}
            zero_column = next(
                column for column in record["contexts"][zero_alias["source_category"]][
                    "relational_columns"]
                if column["objects"] == [])
            assert all(value == 0 for value in zero_column["values"])
        previous_versions = record["lattice_versions"]
        previous_lattices = record["lattices"]


def test_round1_snapshot_matches_first_round_rule_semantics(three):
    snapshot, handoff = three
    legacy = run_first_round(snapshot, handoff, SELECTION_FULL)["round1"]
    multi = run_rounds(snapshot, handoff, SELECTION_FULL, max_rounds=1)["rounds"][0]
    for category in snapshot["objects"]:
        assert lattice_signature(legacy["lattices"][category]) == lattice_signature(
            multi["lattices"][category])
        assert columns_signature({category: legacy["contexts"][category]}, [category]) == (
            columns_signature({category: multi["contexts"][category]}, [category]))
    assert {alias["alias_id"] for alias in legacy["aliases"]} == {
        alias["alias_id"] for alias in multi["aliases"]}
    assert legacy["candidates"] == multi["candidates"] == []


def test_alias_same_extent_changed_intent_keeps_each_round_target_concept(three):
    snapshot, handoff = three
    result = run_rounds(snapshot, handoff, SELECTION_FULL, max_rounds=2)
    first_round, second_round = result["rounds"]
    first = next(alias for alias in first_round["aliases"]
                 if alias["relation_type"] == "membership"
                 and alias["direction"] == "forward"
                 and _names(alias["target_extent"]) == ("X",))
    second = next(alias for alias in second_round["aliases"]
                  if alias["alias_id"] == first["alias_id"])
    assert first["target_extent"] == second["target_extent"]
    assert first["input_lattice_id"] == result["initial_lattices"]["communities"]["id"]
    assert first["target_concept"]["intent"] != second["target_concept"]["intent"]
    assert second["input_lattice_version"] == first_round["lattices"]["communities"]["version"]
    assert [item["round"] for item in second["readings"]] == [1, 2]
    previous_concepts = first_round["lattices"]["communities"]["concepts"]
    concept = next(item for item in previous_concepts
                   if item["id"] == second["target_concept"]["id"])
    assert sorted(concept["objects"]) == second["target_concept"]["extent"]
    assert list(concept["attributes"]) == second["target_concept"]["intent"]



