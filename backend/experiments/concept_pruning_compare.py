"""核對六人未剪枝結果、正式 E5 基準與封存脈絡重跑的一致性。"""
from concept_pruning_identities import (
    candidate_keys, candidate_map, community_keys, community_members,
    community_sources_map, concept_keys, full_people, overlap_key,
    people_names, result_candidates, result_communities, result_concepts,
    result_overlap,
)
from experiment_common import dict_or_empty

EXPECTED_SIX_EXTENTS = {
    (), ("C",), ("A", "B", "C"), ("D", "E", "F"),
    ("C", "D", "E", "F"), ("A", "B", "C", "D", "E", "F"),
}
EXPECTED_SIX_PRUNED_EXTENTS = {
    ("A", "B", "C"), ("D", "E", "F"),
    ("C", "D", "E", "F"), ("A", "B", "C", "D", "E", "F"),
}
EXPECTED_SIX_CANDIDATES = {("A", "B", "C"), ("D", "E", "F"), ("C", "D", "E", "F")}
EXPECTED_SIX_COMMUNITIES = {("A", "B", "C"), ("C", "D", "E", "F")}
EXPECTED_SIX_OVERLAP = ("C",)


def _expected_six_checks(pipeline_result, prefix, expected_extents):
    concepts = result_concepts(pipeline_result)
    candidates = result_candidates(pipeline_result)
    communities = result_communities(pipeline_result)
    overlap = result_overlap(pipeline_result)
    return {
        f"{prefix}concepts_have_extent_and_intent": bool(concepts) and all(
            isinstance(row.get("extent"), list) and isinstance(row.get("intent"), list)
            for row in concepts),
        f"{prefix}concepts_extents_match_expected_six": (
            {people_names(row["extent"]) for row in concepts} == expected_extents),
        f"{prefix}candidates_match_expected_six": (
            {people_names(row["people"]) for row in candidates}
            == EXPECTED_SIX_CANDIDATES),
        f"{prefix}communities_match_expected_six": (
            {people_names(group["people"]) for group in communities}
            == EXPECTED_SIX_COMMUNITIES),
        f"{prefix}overlapping_members_match_expected_six": (
            people_names(overlap) == EXPECTED_SIX_OVERLAP),
    }


def expected_six_person_checks(pipeline_result):
    return _expected_six_checks(pipeline_result, "", EXPECTED_SIX_EXTENTS)


def expected_six_person_pruned_checks(pipeline_result):
    return _expected_six_checks(
        pipeline_result, "pruned_", EXPECTED_SIX_PRUNED_EXTENTS)


def _pruning_enabled(config):
    pruning = config.get("pruning")
    if isinstance(pruning, dict):
        return pruning.get("enabled") is True
    return pruning is True


def _formal_is_unpruned(formal_record):
    config = formal_record.get("config") or {}
    rca = formal_record.get("rca") or {}
    return (
        formal_record.get("formal_e5") is True
        and config.get("mode") == "E5"
        and config.get("scaling_rule") == "one_round_existential"
        and rca.get("status") == "complete"
        and rca.get("comparison_kind") == "formal"
        and not _pruning_enabled(config)
    )


def compare_formal_e5(pipeline_result, formal_record, *, minimum_support=None):
    rca = formal_record.get("rca") or {}
    results = formal_record.get("results") or []
    if not results:
        raise ValueError("正式 E5 紀錄缺少結果。")
    formal_result = results[0]
    formal_candidates = rca.get("candidates") or []
    formal_concepts = rca.get("scaled_concepts") or []
    if minimum_support is not None:
        formal_concepts = [
            row for row in formal_concepts
            if len(row.get("objects", [])) >= minimum_support
        ]
    formal_view = {
        "enumeration": {"concepts": formal_concepts},
        "candidate_selection": {"candidates": formal_candidates},
        "clustering_result": {
            "communities": formal_result.get("communities") or [],
            "overlapping_members": formal_result.get("overlapping_members") or [],
        },
    }
    checks = _common_comparison_checks(formal_view, pipeline_result)
    actual_candidates = result_candidates(pipeline_result)
    checks.update({
        "candidate_people_match": (
            {full_people(row["people"]) for row in formal_candidates}
            == {full_people(row["people"]) for row in actual_candidates}),
        "candidate_intents_match": (
            candidate_map(formal_candidates, "intent")
            == candidate_map(actual_candidates, "intent")),
        "candidate_sources_match": (
            candidate_map(formal_candidates, "sources")
            == candidate_map(actual_candidates, "sources")),
        "community_members_match": (
            community_members(formal_result.get("communities") or [])
            == community_members(result_communities(pipeline_result))),
    })
    unpruned = _formal_is_unpruned(formal_record)
    comparison = {
        "baseline_run_id": formal_record.get("id"),
        "checks": checks,
        "formal_e5_is_unpruned": unpruned,
        "concept_scope": (
            "threshold_only" if minimum_support is not None else "complete"),
        "passed": unpruned and all(checks.values()),
    }
    if minimum_support is not None:
        comparison["minimum_support"] = minimum_support
    return comparison


def _common_comparison_checks(source, target):
    source_candidates = result_candidates(source)
    target_candidates = result_candidates(target)
    source_communities = result_communities(source)
    target_communities = result_communities(target)
    return {
        "concepts_match": (
            concept_keys(result_concepts(source))
            == concept_keys(result_concepts(target))),
        "candidates_match": (
            candidate_keys(source_candidates) == candidate_keys(target_candidates)),
        "relation_attributes_match": (
            candidate_map(source_candidates, "relation_attributes")
            == candidate_map(target_candidates, "relation_attributes")),
        "supporting_pairs_match": (
            candidate_map(source_candidates, "supporting_pairs")
            == candidate_map(target_candidates, "supporting_pairs")),
        "community_sources_match": (
            community_sources_map(source_communities, source_candidates)
            == community_sources_map(target_communities, target_candidates)),
        "communities_match": (
            community_keys(source_communities, source_candidates)
            == community_keys(target_communities, target_candidates)),
        "overlapping_members_match": (
            overlap_key(result_overlap(source))
            == overlap_key(result_overlap(target))),
    }


def compare_rerun(source_result, pipeline_result, *, pruning_comparison=None):
    checks = _common_comparison_checks(source_result, pipeline_result)
    source_comparison = dict_or_empty(source_result.get("pruning_comparison"))
    if source_comparison:
        if pruning_comparison is not None:
            from concept_pruning_comparison import compare_rerun_groups
            checks.update(compare_rerun_groups(
                source_comparison.get("groups"),
                pruning_comparison.get("groups")))
        else:
            checks["pruning_groups_available"] = False
    return {
        "source_run_id": source_result.get("run_id") if isinstance(source_result, dict) else None,
        "checks": checks,
        "passed": all(checks.values()),
    }
