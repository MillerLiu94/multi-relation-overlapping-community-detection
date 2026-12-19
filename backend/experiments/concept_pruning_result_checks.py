"""兩組結果共用的候選、社群與來源身分比較，以及重跑分組核對。"""
from concept_pruning_groups import (
    GROUP_NAMES, counts_of, enumeration_of, pruning_records_of,
)
from concept_pruning_identities import (
    candidate_keys, candidate_map, community_keys, community_sources_map,
    concept_keys, overlap_key, result_candidates, result_communities,
    result_concepts, result_overlap,
)
from concept_pruning_shared import prefixed_checks


def common_comparison_checks(source, target):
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


def compare_rerun_groups(source_groups, target_groups):
    checks = {}
    for name in GROUP_NAMES:
        source = (source_groups or {}).get(name)
        target = (target_groups or {}).get(name)
        if not isinstance(source, dict) or not isinstance(target, dict):
            checks[f"{name}_group_present"] = False
            continue
        checks.update(prefixed_checks(
            f"{name}_", common_comparison_checks(source, target)))
        source_enum = enumeration_of(source)
        target_enum = enumeration_of(target)
        checks[f"{name}_branch_counts_match"] = (
            counts_of(source) == counts_of(target))
        checks[f"{name}_pruning_records_match"] = (
            pruning_records_of(source) == pruning_records_of(target))
        checks[f"{name}_enumeration_settings_match"] = (
            source_enum.get("enumerator_version")
            == target_enum.get("enumerator_version")
            and source_enum.get("minimum_support")
            == target_enum.get("minimum_support")
            and source_enum.get("pruning_enabled")
            == target_enum.get("pruning_enabled")
        )
        checks[f"{name}_group_settings_match"] = (
            source.get("settings") == target.get("settings"))
    return checks
