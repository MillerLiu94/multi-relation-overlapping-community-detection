"""Section 7 六人兩組候選、社群來源與重跑一致性驗收。"""
import copy
import json
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import concept_pruning_comparison
import run_apriori_pruning as script
from experiment_common import short_tuple

EXPECTED_CANDIDATES = {("A", "B", "C"), ("D", "E", "F"), ("C", "D", "E", "F")}
EXPECTED_COMMUNITIES = {("A", "B", "C"), ("C", "D", "E", "F")}
LEGACY_CONTEXT = (
    Path(__file__).resolve().parents[2] / "data" / "experiments"
    / "rca-research-comparisons" / "apriori-concept-pruning" / "runs"
    / "20261219T081825Z-dd44ea28" / "context.json"
)


def _names(uris):
    return short_tuple(uris)


@pytest.fixture(scope="module")
def pruned_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("apriori-pruning-groups")
    info = script.run(output_root=root, run_id="pruned-run")
    run_dir = Path(info["run_dir"])
    return {
        "root": root, "run_dir": run_dir,
        "result": json.loads((run_dir / "result.json").read_text(encoding="utf-8")),
        "context": json.loads((run_dir / "context.json").read_text(encoding="utf-8")),
        "summary": (run_dir / "meeting-summary.md").read_text(encoding="utf-8"),
    }


def _candidate_view(group):
    return {
        _names(row["people"]): (
            tuple(sorted(row["intent"])),
            tuple(sorted(row["relation_attributes"])),
            tuple(sorted(tuple(pair) for pair in row["supporting_pairs"])),
            tuple(sorted(row["initial_concepts"])),
            tuple(sorted(row["original_attribute_people"])),
            row["relation_attributes_narrowed"],
        )
        for row in group["candidate_selection"]["candidates"]
    }


def _community_view(group):
    candidates = {
        row["concept_id"]: row
        for row in group["candidate_selection"]["candidates"]
    }
    view = {}
    for community in group["clustering_result"]["communities"]:
        sources = []
        for source in community["candidate_sources"]:
            candidate = candidates[source["candidate_id"]]
            sources.append((
                tuple(sorted(candidate["intent"])),
                tuple(sorted(candidate["relation_attributes"])),
                tuple(sorted(tuple(pair) for pair in candidate["supporting_pairs"])),
                tuple(sorted(source["initial_concepts"])),
                tuple(sorted(source["relation_attributes"])),
                tuple(sorted(tuple(pair) for pair in source["supporting_pairs"])),
            ))
        view[_names(community["people"])] = tuple(sorted(sources))
    return view


def test_both_groups_match_candidates_communities_and_sources(pruned_run):
    result = pruned_run["result"]
    comparison = result["pruning_comparison"]
    groups = comparison["groups"]
    for name in ("unpruned", "pruned"):
        group = groups[name]
        assert {
            _names(row["people"])
            for row in group["candidate_selection"]["candidates"]
        } == EXPECTED_CANDIDATES
        assert {
            _names(row["people"])
            for row in group["clustering_result"]["communities"]
        } == EXPECTED_COMMUNITIES
        assert _names(group["clustering_result"]["overlapping_members"]) == ("C",)
        assert all(group["candidate_selection"]["candidates"])
    assert _candidate_view(groups["unpruned"]) == _candidate_view(groups["pruned"])
    assert _community_view(groups["unpruned"]) == _community_view(groups["pruned"])
    assert all(_candidate_view(groups["pruned"]).values())
    assert all(_community_view(groups["pruned"]).values())
    assert comparison["passed"] is True
    assert all(comparison["checks"].values())
    assert comparison["formal_e5_comparison"]["passed"] is True
    assert result["formal_e5_comparison"]["passed"] is True
    assert result["acceptance"]["passed"] is True


def test_rerun_reproduces_both_groups_records_and_branch_counts(pruned_run):
    info = script.rerun(
        pruned_run["run_dir"] / "context.json",
        output_root=pruned_run["root"], run_id="pruned-rerun")
    rerun_result = info["result"]
    assert rerun_result["acceptance"]["passed"] is True
    assert rerun_result["pruning_comparison"]["passed"] is True
    assert rerun_result["rerun_comparison"]["passed"] is True
    checks = rerun_result["rerun_comparison"]["checks"]
    for name in ("unpruned", "pruned"):
        assert checks[f"{name}_branch_counts_match"] is True
        assert checks[f"{name}_pruning_records_match"] is True
        source = pruned_run["result"]["pruning_comparison"]["groups"][name]
        target = rerun_result["pruning_comparison"]["groups"][name]
        assert source["enumeration"]["counts"] == target["enumeration"]["counts"]
        assert source["enumeration"]["pruning_records"] == (
            target["enumeration"]["pruning_records"])


def test_comparison_rejects_missing_threshold_concept_or_tampered_record(pruned_run):
    context = pruned_run["context"]
    groups = copy.deepcopy(
        pruned_run["result"]["pruning_comparison"]["groups"])
    missing = copy.deepcopy(groups)
    missing["pruned"]["enumeration"]["concepts"] = [
        row for row in missing["pruned"]["enumeration"]["concepts"]
        if len(row["extent"]) < 6
    ]
    broken = concept_pruning_comparison.build_pruning_comparison(context, missing)
    assert broken["passed"] is False
    assert broken["checks"]["full_population_concepts_match"] is False
    tampered = copy.deepcopy(groups)
    tampered["pruned"]["enumeration"]["pruning_records"][0]["support"] = 3
    broken = concept_pruning_comparison.build_pruning_comparison(context, tampered)
    assert broken["passed"] is False
    assert broken["checks"]["pruning_record_supports_below_threshold"] is False
    assert broken["checks"]["pruning_record_supports_match_archived_matrix"] is False


def test_rerun_of_legacy_archived_baseline_without_pruning_comparison(tmp_path):
    assert LEGACY_CONTEXT.is_file()
    info = script.rerun(
        LEGACY_CONTEXT, output_root=tmp_path, run_id="legacy-rerun")
    result = info["result"]
    assert result["acceptance"]["passed"] is True
    assert result["rerun_comparison"]["passed"] is True
    assert "pruning_groups_available" not in result["rerun_comparison"]["checks"]
    pruned = result["pruning_comparison"]["groups"]["pruned"]
    assert pruned["enumeration"]["pruning_records"]
