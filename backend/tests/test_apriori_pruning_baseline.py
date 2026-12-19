"""Section 7 六人未剪枝基準的研究入口驗收。"""
import json
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import run_apriori_pruning as script
from experiment_common import short_tuple

FORMAL_RECORD = (
    Path(__file__).resolve().parents[2] / "data" / "experiments"
    / "rca-research-comparisons" / "candidate-scope-comparison" / "runs"
    / "20261218T061026Z-71b1f5d3" / "records" / "community-experiments"
    / "candidateScopeSix" / "4d99537e7bab4caab107a38fbeaaa2ba.json"
)


def _extents(concepts):
    return {tuple(sorted(short_tuple(row["extent"]))) for row in concepts}


@pytest.fixture(scope="module")
def baseline_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("apriori-pruning-baseline")
    info = script.run(output_root=root, run_id="test-run")
    result = json.loads((root / "test-run" / "result.json").read_text(encoding="utf-8"))
    return root / "test-run", info, result


def test_six_person_unpruned_concepts_candidates_and_communities(baseline_run):
    _, _, result = baseline_run
    concepts = result["enumeration"]["concepts"]
    assert _extents(concepts) == {
        (), ("C",), ("A", "B", "C"), ("D", "E", "F"),
        ("C", "D", "E", "F"), ("A", "B", "C", "D", "E", "F"),
    }
    intents = {
        tuple(sorted(short_tuple(row["extent"]))): set(row["intent"])
        for row in concepts
    }
    assert intents[("A", "B", "C")] == {
        "interest:人工智慧", "rca:1:R3", "rca:2:R3"}
    assert intents[("D", "E", "F")] == {"rca:1:R4", "rca:2:R4"}
    assert intents[("C", "D", "E", "F")] == {"rca:2:R4"}
    assert intents[("A", "B", "C", "D", "E", "F")] == set()

    selection = result["candidate_selection"]
    assert {
        tuple(sorted(short_tuple(row["people"]))) for row in selection["candidates"]
    } == {("A", "B", "C"), ("D", "E", "F"), ("C", "D", "E", "F")}

    clustering = result["clustering_result"]
    assert {
        tuple(sorted(short_tuple(group["people"]))) for group in clustering["communities"]
    } == {("A", "B", "C"), ("C", "D", "E", "F")}
    assert short_tuple(clustering["overlapping_members"]) == ("C",)
    for group in clustering["communities"]:
        assert group["candidate_sources"]
        for source in group["candidate_sources"]:
            assert source["relation_attributes"]
            assert source["supporting_pairs"]
            assert source["initial_concepts"]

    comparison = result["formal_e5_comparison"]
    assert comparison["baseline_run_id"] == FORMAL_RECORD.stem
    assert comparison["checks"]["concepts_match"] is True
    assert comparison["checks"]["candidates_match"] is True
    assert comparison["checks"]["relation_attributes_match"] is True
    assert comparison["checks"]["supporting_pairs_match"] is True
    assert comparison["checks"]["community_sources_match"] is True
    assert comparison["passed"] is True
    assert result["acceptance"]["passed"] is True


def test_six_person_baseline_matches_saved_formal_e5_record(baseline_run):
    _, _, result = baseline_run
    formal = json.loads(FORMAL_RECORD.read_text(encoding="utf-8"))
    assert formal["formal_e5"] is True
    assert formal["config"]["scaling_rule"] == "one_round_existential"
    assert result["formal_e5_comparison"]["formal_e5_is_unpruned"] is True
    by_people = {
        tuple(sorted(short_tuple(row["people"]))): row
        for row in result["candidate_selection"]["candidates"]
    }
    for candidate in formal["rca"]["candidates"]:
        key = tuple(sorted(short_tuple(candidate["people"])))
        actual = by_people[key]
        assert set(actual["relation_attributes"]) == set(candidate["relation_attributes"])
        assert {tuple(pair) for pair in actual["supporting_pairs"]} == {
            tuple(pair) for pair in candidate["supporting_pairs"]}
        assert set(actual["intent"]) == set(candidate["intent"])


def test_acceptance_checks_reject_malformed_context_without_crashing():
    import concept_pruning_report
    assert concept_pruning_report.acceptance_checks(None, {})["passed"] is False
    assert concept_pruning_report.archive_checks(
        {"matrix": []})["context_structure_valid"] is False


def test_formal_unpruned_accepts_explicitly_disabled_pruning(baseline_run):
    import copy
    import concept_pruning_compare
    _, _, result = baseline_run
    formal = json.loads(FORMAL_RECORD.read_text(encoding="utf-8"))
    disabled = copy.deepcopy(formal)
    disabled["config"]["pruning"] = {"enabled": False}
    assert concept_pruning_compare.compare_formal_e5(
        result, disabled)["formal_e5_is_unpruned"] is True
    enabled = copy.deepcopy(formal)
    enabled["config"]["pruning"] = {"enabled": True}
    assert concept_pruning_compare.compare_formal_e5(
        result, enabled)["formal_e5_is_unpruned"] is False


def test_candidate_map_keeps_duplicate_people_candidates():
    import concept_pruning_identities as identities
    candidates = [
        {"people": ["https://example.org/X", "https://example.org/Y"],
         "intent": ["a"], "relation_attributes": ["r1"],
         "initial_concepts": [1], "supporting_pairs": []},
        {"people": ["https://example.org/X", "https://example.org/Y"],
         "intent": ["b"], "relation_attributes": ["r2"],
         "initial_concepts": [1], "supporting_pairs": []},
    ]
    mapping = identities.candidate_map(candidates, "relation_attributes")
    assert len(mapping) == 2
    assert {row[1] for row in mapping} == {("r1",), ("r2",)}
