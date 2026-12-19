"""建立剪枝組與未剪枝組的共用輸入、結果與來源一致性核對。"""
from concept_pruning_groups import (
    enumeration_of, group_pair, paired_groups, pruning_records_of,
)
from concept_pruning_identities import (
    candidate_map, concept_key, concept_keys, result_candidates,
    result_concepts,
)
from concept_pruning_records import pruning_record_checks
from concept_pruning_result_checks import common_comparison_checks
from concept_pruning_shared import (
    count_checks, prefixed_checks, settings_checks, shared_inputs,
)


def _result_checks(context, groups):
    unpruned, pruned = group_pair(groups)
    threshold = (context.get("distance") or {}).get("minimum_size")
    unpruned_concepts = result_concepts(unpruned)
    pruned_concepts = result_concepts(pruned)
    threshold_concepts = [
        row for row in unpruned_concepts
        if isinstance(row, dict) and len(row.get("extent", [])) >= threshold
    ]
    threshold_view = {
        **unpruned,
        "enumeration": {
            **enumeration_of(unpruned),
            "concepts": threshold_concepts,
        },
    }
    common = common_comparison_checks(threshold_view, pruned)
    pruned_keys = concept_keys(pruned_concepts)
    boundary = [
        row for row in unpruned_concepts
        if isinstance(row, dict) and len(row.get("extent", [])) == threshold
    ]
    all_people = set((context.get("matrix") or {}).get("people") or [])
    full_unpruned = {
        concept_key(row) for row in threshold_concepts
        if set(row.get("extent", [])) == all_people
    }
    full_pruned = {
        concept_key(row) for row in pruned_concepts
        if isinstance(row, dict) and set(row.get("extent", [])) == all_people
    }
    checks = {
        "threshold_concepts_match": (
            concept_keys(threshold_concepts) == pruned_keys),
        "pruned_retained_concepts_meet_threshold": all(
            len(row.get("extent", [])) >= threshold
            for row in pruned_concepts if isinstance(row, dict)),
        "pruned_retains_threshold_boundary_concepts": all(
            concept_key(row) in pruned_keys for row in boundary),
        "full_population_concepts_match": (
            bool(all_people) and full_unpruned == full_pruned),
        "candidate_intents_match": (
            candidate_map(result_candidates(unpruned), "intent")
            == candidate_map(result_candidates(pruned), "intent")),
    }
    for key in (
        "candidates_match", "relation_attributes_match",
        "supporting_pairs_match", "community_sources_match",
        "communities_match", "overlapping_members_match",
    ):
        checks[key] = bool(common.get(key))
    checks.update(pruning_record_checks(
        context.get("matrix") or {},
        pruning_records_of(pruned),
        threshold, unpruned_concepts))
    return checks


def build_pruning_comparison(context, groups, *, context_record=None,
                             formal_comparison=None):
    unpruned, pruned = group_pair(groups)
    checks = settings_checks(context, groups)
    checks.update(count_checks(groups))
    checks.update(_result_checks(context, groups))
    if formal_comparison is not None:
        checks["formal_e5_comparison_passed"] = (
            formal_comparison.get("passed") is True)
        checks.update(prefixed_checks(
            "formal_e5_", formal_comparison.get("checks")))
    comparison = {
        "shared": shared_inputs(context, context_record),
        "settings": {
            "unpruned": unpruned.get("settings"),
            "pruned": pruned.get("settings"),
        },
        "groups": paired_groups(unpruned, pruned),
        "checks": checks,
        "passed": all(checks.values()),
    }
    if formal_comparison is not None:
        comparison["formal_e5_comparison"] = formal_comparison
    return comparison
