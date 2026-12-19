"""重算較大合成計時脈絡的選定指標、資格與挑選條件。"""
from experiment_common import dict_or_empty


def _concepts(result):
    enumeration = dict_or_empty(dict_or_empty(result).get("enumeration"))
    concepts = enumeration.get("concepts")
    return concepts if isinstance(concepts, list) else []


def _candidates(result):
    selection = dict_or_empty(
        dict_or_empty(result).get("candidate_selection"))
    candidates = selection.get("candidates")
    return candidates if isinstance(candidates, list) else []


def recomputed_metrics(context, pipeline_result, pruning_comparison):
    matrix = dict_or_empty(context.get("matrix"))
    distance = dict_or_empty(context.get("distance"))
    source = dict_or_empty(context.get("source"))
    people = matrix.get("people")
    columns = matrix.get("columns")
    relation_attributes = matrix.get("relation_attributes")
    people = people if isinstance(people, list) else []
    columns = columns if isinstance(columns, list) else []
    relation_attributes = (
        relation_attributes if isinstance(relation_attributes, list) else [])
    metrics = {
        "people": len(people),
        "columns": len(columns),
        "matrix_cells": len(people) * len(columns),
        "relation_attributes": len(relation_attributes),
    }
    initial = dict_or_empty(source.get("initial_lattice")).get("concept_count")
    if type(initial) is int:
        metrics["initial_concepts"] = initial
    communities = distance.get("e4_communities")
    if isinstance(communities, list):
        metrics["e4_community_count"] = len(communities)
    overlap = distance.get("e4_overlapping_members")
    if isinstance(overlap, list):
        metrics["overlapping_member_count"] = len(overlap)
    threshold = distance.get("minimum_size")
    if pipeline_result is not None:
        concepts = _concepts(pipeline_result)
        candidates = _candidates(pipeline_result)
        metrics["retained_concepts"] = len(concepts)
        metrics["candidate_count"] = len(candidates)
        if type(threshold) is int:
            metrics["low_support_concept_count"] = sum(
                1 for row in concepts
                if isinstance(row, dict)
                and isinstance(row.get("extent"), list)
                and len(row["extent"]) < threshold)
            metrics["nonempty_low_support_concept_count"] = sum(
                1 for row in concepts
                if isinstance(row, dict)
                and isinstance(row.get("extent"), list)
                and 0 < len(row["extent"]) < threshold)
    if pruning_comparison is not None:
        groups = dict_or_empty(dict_or_empty(pruning_comparison).get("groups"))
        pruned = dict_or_empty(groups.get("pruned"))
        enumeration = dict_or_empty(pruned.get("enumeration"))
        counts = dict_or_empty(enumeration.get("counts"))
        if type(counts.get("pruned_branches")) is int:
            metrics["pruned_branches"] = counts["pruned_branches"]
    return metrics


def valid_criteria(criteria):
    return (
        isinstance(criteria.get("ranking"), list)
        and bool(criteria["ranking"])
        and all(isinstance(field, str) and field for field in criteria["ranking"])
        and type(criteria.get("minimum_people_exclusive")) is int
        and criteria["minimum_people_exclusive"] > 0
        and type(criteria.get("minimum_pruned_branches")) is int
        and criteria["minimum_pruned_branches"] > 0
        and type(criteria.get("minimum_candidates")) is int
        and criteria["minimum_candidates"] > 0
        and criteria.get("ranking_order") == "descending"
    )


def metrics_eligible(criteria, metrics):
    if not valid_criteria(criteria):
        return False
    if criteria.get("requires_larger_than_six_people") is not True:
        return False
    if criteria.get("requires_prunable_branches") is not True:
        return False
    if criteria.get("requires_nonempty_candidates") is not True:
        return False
    return (
        type(metrics.get("people")) is int
        and metrics["people"] > criteria["minimum_people_exclusive"]
        and type(metrics.get("pruned_branches")) is int
        and metrics["pruned_branches"] >= criteria["minimum_pruned_branches"]
        and type(metrics.get("candidate_count")) is int
        and metrics["candidate_count"] >= criteria["minimum_candidates"]
    )


def context_criteria_match(context, criteria):
    distance = dict_or_empty(context.get("distance"))
    source = dict_or_empty(context.get("source"))
    return (
        criteria.get("minimum_size") == distance.get("minimum_size")
        and criteria.get("distance_threshold") == distance.get("threshold")
        and criteria.get("selected_types") == distance.get("selected_types")
        and criteria.get("scaling_rule") == source.get("scaling_rule")
        and criteria.get("rca_rounds") == source.get("rca_rounds")
    )


def metrics_match(benchmark, document, recomputed):
    if not recomputed:
        return False
    recorded = benchmark.get("metrics")
    selected = document.get("selected")
    recorded_selected = dict_or_empty(selected.get("metrics")) if isinstance(
        selected, dict) else {}
    if not isinstance(recorded, dict) or recorded != recorded_selected:
        return False
    return all(recorded.get(key) == value for key, value in recomputed.items())
