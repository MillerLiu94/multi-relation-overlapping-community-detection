"""建立 E5 候選範圍對照的報表檢查與摘要。"""
import json

from app.relationship_analysis.candidate_experiments import CANDIDATE_RULE, RCA_ROUNDS
from app.relationship_analysis.rca_scaling import SCALING_RULE
from candidate_scope_analysis import (
    candidate_source, candidate_summary, people_key, short,
)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def regression_summary(spec, original, fetched, replay, fetched_replay):
    by_members = {
        people_key(candidate["people"]): candidate
        for candidate in original["rca"]["candidates"]
    }
    expected = []
    for names, narrowed in spec["expected_candidates"]:
        candidate = by_members.get(tuple(sorted(names)))
        source = candidate_source(candidate) if candidate is not None else {}
        present = candidate is not None
        expected.append({
            "people": list(names), "present": present,
            "eligible": bool(candidate and candidate.get("eligible")),
            "relation_attributes_narrowed": candidate.get("relation_attributes_narrowed") if present else None,
            "expected_narrowed": narrowed,
            "narrowed_matches": present and candidate.get("relation_attributes_narrowed") is narrowed,
            "source": source,
            "source_present": bool(source.get("initial_concepts")
                                   and source.get("relation_attributes")
                                   and source.get("supporting_pairs")),
        })
    checks = {
        "fetched_equals_created": fetched == original,
        "replay_saved": fetched_replay == replay,
        "replay_parent_matches": replay.get("parent_run_id") == original["id"],
        "replay_config_equal": replay.get("config") == original["config"],
        "replay_results_equal": replay.get("results") == original["results"],
        "replay_candidates_equal": replay.get("rca", {}).get("candidates") == original["rca"]["candidates"],
    }
    passed = (all(checks.values())
              and all(row["present"] and row["eligible"] and row["narrowed_matches"]
                      and row["source_present"] for row in expected))
    return {
        "created": True, **checks,
        "replay_run_id": replay["id"],
        "candidates": [candidate_summary(candidate) for candidate in original["rca"]["candidates"]],
        "expected_candidates": expected,
        "passed": passed,
    }


def _community_names(communities):
    return sorted(sorted(short(person) for person in group["people"]) for group in communities)


def _result_parameters(results):
    return [(row.get("e4_threshold", row.get("threshold")), row.get("minimum_size"),
             tuple(row.get("selected_types") or [])) for row in results]


def _shared_clustering_checks(case):
    shared = case["shared"]
    baseline = case["baseline_group"].get("clustering_inputs") or {}
    study = case["study_group"].get("clustering_inputs") or {}
    baseline_matrices = baseline.get("distance_matrices")
    study_matrices = study.get("distance_matrices")
    baseline_settings = baseline.get("settings")
    study_settings = study.get("settings")
    same_matrices = (
        bool(baseline_matrices)
        and baseline_matrices == study_matrices
        and shared.get("distance_matrices") == baseline_matrices
        and shared.get("same_distance_matrix") is True
        and shared.get("study_uses_same_distance_matrices") is True
    )
    same_settings = (
        bool(baseline_settings)
        and baseline_settings == study_settings
        and shared.get("clustering_settings") == baseline_settings
        and shared.get("same_clustering_settings") is True
    )
    result_parameters = _result_parameters(case["baseline_group"]["results"])
    same_results = result_parameters == _result_parameters(case["study_group"]["results"])
    expected_parameters = [(row["threshold"], row["minimum_size"])
                           for row in baseline_settings or []]
    results_match_settings = [row[:2] for row in result_parameters] == expected_parameters
    return {
        "groups_share_distance_matrix": same_matrices,
        "groups_share_clustering_settings": same_settings and same_results
        and results_match_settings,
    }


def acceptance_checks(spec, case):
    checks = {}
    baseline = {people_key(row["people"]): row
                for row in case["input_candidates"]["baseline"]}
    for names, narrowed in spec["expected_candidates"]:
        key = tuple(sorted(names))
        row = baseline.get(key)
        code = "".join(names)
        checks[f"candidate_{code}_present"] = row is not None
        checks[f"candidate_{code}_narrowed_{narrowed}"] = (
            row is not None and row["relation_attributes_narrowed"] is narrowed)
    excluded = {people_key(row["people"])
                for row in case["input_candidates"]["study_excluded"]}
    checks["study_excluded_expected"] = excluded == {
        tuple(sorted(names)) for names in spec["expected_study_excluded"]}
    checks["study_only_narrowed_candidates"] = all(
        row["relation_attributes_narrowed"] is True
        for row in case["input_candidates"]["study"])
    checks["formal_e5_regression_passed"] = case["formal_e5_regression"]["passed"]
    checks["baseline_results_match_formal_e5"] = case["shared"]["baseline_results_match_formal_e5"]
    shared_checks = _shared_clustering_checks(case)
    checks.update(shared_checks)
    checks["shared_distance_matrix_recorded"] = (
        bool(case["shared"]["distance_matrices"]) and all(shared_checks.values()))
    for diff in case["differences"]["threshold_results"]:
        threshold = diff["threshold"]
        if spec["expect_same_output"]:
            checks[f"threshold_{threshold}_same_communities"] = diff["same_communities"]
            checks[f"threshold_{threshold}_same_overlap"] = diff["same_overlapping_members"]
        else:
            checks[f"threshold_{threshold}_communities_changed"] = not diff["same_communities"]
    if spec["expected_baseline_communities"] is not None:
        baseline_result = case["baseline_group"]["results"][0]
        study_result = case["study_group"]["results"][0]
        checks["baseline_communities_match_spec"] = (
            _community_names(baseline_result["communities"])
            == sorted(sorted(group) for group in spec["expected_baseline_communities"]))
        checks["baseline_overlap_matches_spec"] = (
            [short(p) for p in baseline_result["overlapping_members"]]
            == list(spec["expected_baseline_overlap"]))
        checks["study_communities_match_spec"] = (
            _community_names(study_result["communities"])
            == sorted(sorted(group) for group in spec["expected_study_communities"]))
        checks["study_overlap_matches_spec"] = (
            [short(p) for p in study_result["overlapping_members"]]
            == list(spec["expected_study_overlap"]))
    return {"checks": checks, "passed": all(checks.values())}


def comparison_rules():
    return {
        "mode": "E5", "rca_rounds": RCA_ROUNDS, "scaling_rule": SCALING_RULE,
        "candidate_rule": CANDIDATE_RULE,
        "baseline_group": "正式 E5 全部合格候選",
        "study_group": "僅保留 relation_attributes_narrowed 為 true 的候選",
        "scope_diagnostic": "比較符合原有人物屬性的集合與完整外延；無原有屬性時以全體人物為基準，完整外延為真子集才判為縮小",
        "clustering": "兩組共用同一份 E4 距離矩陣、門檻、最小群規模、候選內極大團、同群去重及嚴格子集排除規則",
    }
