"""正式 E5 候選範圍對照的研究腳本驗收。"""
import json
import sys
from copy import deepcopy
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import candidate_scope_cases
import candidate_scope_report
import run_candidate_scope_comparison as script


def _short(uris):
    return [uri.rsplit("/", 1)[-1] for uri in uris]


@pytest.fixture(scope="module")
def scope_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("candidate-scope")
    info = script.run(output_root=root, run_id="test-run")
    assert Path(info["run_dir"]) == root / "test-run"
    result = json.loads((root / "test-run" / "result.json").read_text(encoding="utf-8"))
    return root / "test-run", result


def test_six_person_case_excludes_abc_and_outputs_base_communities(scope_run):
    _, result = scope_run
    case = result["cases"]["sixPerson"]
    baseline = case["baseline_group"]["results"][0]
    study = case["study_group"]["results"][0]
    assert [[_short(group["people"]) for group in baseline["communities"]]] == [[
        ["A", "B", "C"], ["C", "D", "E", "F"]]]
    assert _short(baseline["overlapping_members"]) == ["C"]
    assert [_short(group["people"]) for group in study["communities"]] == [
        ["C", "D", "E", "F"]]
    assert study["overlapping_members"] == []

    baseline_candidates = {
        tuple(_short(row["people"])): row
        for row in case["input_candidates"]["baseline"]
    }
    assert baseline_candidates[("A", "B", "C")]["relation_attributes_narrowed"] is False
    assert baseline_candidates[("C", "D", "E", "F")]["relation_attributes_narrowed"] is True
    study_candidates = {
        tuple(_short(row["people"])): row
        for row in case["input_candidates"]["study"]
    }
    assert ("A", "B", "C") not in study_candidates
    assert study_candidates[("C", "D", "E", "F")]["relation_attributes_narrowed"] is True
    excluded = case["input_candidates"]["study_excluded"]
    assert [[_short(row["people"])] for row in excluded] == [[["A", "B", "C"]]]
    assert excluded[0]["exclusion_reason"] == "relation_attributes_not_narrowed"
    assert excluded[0]["relation_attributes_narrowed"] is False
    assert case["shared"]["same_distance_matrix"] is True
    assert case["shared"]["thresholds"] == [0.5]
    assert case["shared"]["minimum_size"] == 3
    for group in baseline["communities"]:
        assert group["candidate_sources"]
        assert set(group["candidate_sources"][0]) >= {
            "candidate_id", "initial_concepts", "relation_attributes", "supporting_pairs"}
    differences = case["differences"]["threshold_results"][0]
    assert differences["same_communities"] is False
    assert differences["removed_communities"][0]["candidate_sources"]
    assert differences["removed_communities"][0]["people"] == [
        uri for uri in baseline["communities"][0]["people"]]


def test_five_person_case_removes_pqr_but_keeps_communities_and_sources(scope_run):
    _, result = scope_run
    case = result["cases"]["fivePerson"]
    baseline_candidates = {
        tuple(_short(row["people"])): row
        for row in case["input_candidates"]["baseline"]
    }
    assert set(baseline_candidates) == {("P", "Q", "R"), ("P", "Q", "R", "S")}
    assert baseline_candidates[("P", "Q", "R")]["relation_attributes_narrowed"] is False
    assert baseline_candidates[("P", "Q", "R", "S")]["relation_attributes_narrowed"] is True
    assert [tuple(_short(row["people"])) for row in case["input_candidates"]["study"]] == [
        ("P", "Q", "R", "S")]
    excluded = case["input_candidates"]["study_excluded"]
    assert [tuple(_short(row["people"])) for row in excluded] == [("P", "Q", "R")]
    assert excluded[0]["exclusion_reason"] == "relation_attributes_not_narrowed"
    assert excluded[0]["source"]["initial_concepts"]
    assert excluded[0]["source"]["relation_attributes"]
    assert excluded[0]["source"]["supporting_pairs"]

    baseline = case["baseline_group"]["results"][0]
    study = case["study_group"]["results"][0]
    assert baseline["communities"] == study["communities"]
    assert baseline["overlapping_members"] == study["overlapping_members"]
    differences = case["differences"]["threshold_results"][0]
    assert differences["same_communities"] is True
    assert differences["same_overlapping_members"] is True
    assert differences["removed_communities"] == []
    assert differences["source_changes"] == []


def test_acceptance_rejects_divergent_study_clustering_inputs(scope_run):
    _, result = scope_run
    spec = next(row for row in candidate_scope_cases.CASE_SPECS
                if row["key"] == "sixPerson")
    case = deepcopy(result["cases"]["sixPerson"])
    assert candidate_scope_report.acceptance_checks(spec, case)["passed"] is True
    assert case["shared"]["same_clustering_settings"] is True
    assert case["baseline_group"]["clustering_inputs"] == case["study_group"]["clustering_inputs"]
    case["study_group"]["results"][0]["e4_threshold"] = 0.2
    assert candidate_scope_report.acceptance_checks(spec, case)["passed"] is False
    case = deepcopy(result["cases"]["sixPerson"])
    case["study_group"]["clustering_inputs"]["distance_matrices"][0]["distance_matrix"][0][1] = 0.99
    assert candidate_scope_report.acceptance_checks(spec, case)["passed"] is False
    case = deepcopy(result["cases"]["sixPerson"])
    case["shared"]["same_clustering_settings"] = False
    assert candidate_scope_report.acceptance_checks(spec, case)["passed"] is False


def test_formal_e5_regression_checks_are_recorded(scope_run):
    _, result = scope_run
    for key, expected_narrowed in (
        ("fivePerson", {("P", "Q", "R"): False, ("P", "Q", "R", "S"): True}),
        ("sixPerson", {("A", "B", "C"): False, ("C", "D", "E", "F"): True}),
    ):
        regression = result["cases"][key]["formal_e5_regression"]
        assert regression["passed"] is True
        assert regression["created"] is True
        assert regression["fetched_equals_created"] is True
        assert regression["replay_parent_matches"] is True
        assert regression["replay_config_equal"] is True
        assert regression["replay_results_equal"] is True
        assert regression["replay_candidates_equal"] is True
        found = {
            tuple(_short(row["people"])): row["relation_attributes_narrowed"]
            for row in regression["candidates"]
        }
        for people, narrowed in expected_narrowed.items():
            assert found[people] is narrowed
        assert all(row["eligible"] for row in regression["candidates"])
        assert all(row["source"]["initial_concepts"] for row in regression["candidates"])
        assert all(row["source"]["relation_attributes"] for row in regression["candidates"])
        assert all(row["source"]["supporting_pairs"] for row in regression["candidates"])
