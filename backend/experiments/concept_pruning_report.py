"""未剪枝基準的封存、六人預期值、正式 E5 與重跑驗收檢查。"""
from concept_pruning_benchmark_checks import (
    benchmark_baseline_checks, benchmark_pruning_checks,
    is_six_person_context,
)
from concept_pruning_benchmark_selection_checks import (
    benchmark_selection_checks,
)
from concept_pruning_compare import (
    expected_six_person_checks, expected_six_person_pruned_checks,
)
from concept_pruning_context import validate_context
from concept_pruning_shared import prefixed_checks
from experiment_common import dict_or_empty


def _list(value):
    return value if isinstance(value, list) else []


def archive_checks(context):
    if not isinstance(context, dict):
        return {"context_structure_valid": False}
    try:
        validate_context(context)
        valid = True
    except ValueError:
        valid = False
    matrix = dict_or_empty(context.get("matrix"))
    distance = dict_or_empty(context.get("distance"))
    source = dict_or_empty(context.get("source"))
    formal = dict_or_empty(context.get("formal_e5_baseline"))
    settings = dict_or_empty(context.get("settings"))
    relation_attributes = _list(matrix.get("relation_attributes"))
    distance_people = _list(distance.get("people"))
    distance_matrix = _list(distance.get("matrix"))
    pruning = dict_or_empty(settings.get("pruning"))
    people = _list(matrix.get("people"))
    columns = _list(matrix.get("columns"))
    values = _list(matrix.get("values"))
    original_attributes = dict_or_empty(matrix.get("original_attributes"))
    checks = {
        "context_structure_valid": valid,
        "matrix_people_and_columns_ordered": (
            bool(people) and bool(columns) and bool(values)
            and len(values) == len(people)
            and all(isinstance(row, list) and len(row) == len(columns)
                    for row in values)),
        "original_attributes_archived": bool(original_attributes.get("columns")),
        "relation_attributes_sources_and_pairs_archived": (
            bool(relation_attributes) and all(
                isinstance(row, dict) and isinstance(row.get("id"), str) and row["id"]
                and isinstance(row.get("objects"), list)
                and isinstance(row.get("supporting_pairs"), list)
                and isinstance(row.get("supporting_pairs_by_person"), dict)
                for row in relation_attributes)),
        "distance_matrix_and_person_order_archived": (
            bool(distance_people) and len(distance_matrix) == len(distance_people)
            and all(isinstance(row, list) and len(row) == len(distance_people)
                    for row in distance_matrix)),
        "distance_settings_and_algorithm_version_archived": (
            all(distance.get(field) is not None for field in (
                "threshold", "minimum_size", "selected_types", "weights",
                "algorithm_version", "candidate_clustering_rule",
                "candidate_clustering_version"))),
        "provenance_links_present": (
            bool(context.get("data_version")) and "source_stage" in source
            and bool(formal.get("formal_e5_run_id"))
            and bool(dict_or_empty(formal.get("record")).get("path"))),
        "unpruned_baseline_settings": (
            pruning.get("enabled") is False and pruning.get("position") == "none"
            and settings.get("support_threshold") == distance.get("minimum_size")),
        "enumerator_version_recorded": bool(settings.get("enumerator_version")),
    }
    return checks


def acceptance_checks(context, pipeline_result, formal_comparison=None,
                      rerun_comparison=None, pruning_comparison=None):
    six_person = is_six_person_context(context)
    checks = archive_checks(context)
    if six_person:
        checks.update(expected_six_person_checks(pipeline_result))
    else:
        checks.update(benchmark_baseline_checks(context, pipeline_result))
        checks.update(benchmark_selection_checks(
            context, pipeline_result, pruning_comparison))
    if formal_comparison is not None:
        checks["formal_e5_is_unpruned"] = (
            formal_comparison.get("formal_e5_is_unpruned") is True)
        checks["formal_e5_comparison_passed"] = (
            formal_comparison.get("passed") is True)
        checks.update(prefixed_checks(
            "formal_e5_", formal_comparison.get("checks")))
    if pruning_comparison is not None:
        pruning_comparison = dict_or_empty(pruning_comparison)
        checks["pruning_comparison_passed"] = (
            pruning_comparison.get("passed") is True)
        checks.update(prefixed_checks(
            "pruning_", pruning_comparison.get("checks")))
        if six_person:
            pruned = dict_or_empty(pruning_comparison.get("groups")).get("pruned")
            if isinstance(pruned, dict):
                checks.update(expected_six_person_pruned_checks(pruned))
            else:
                checks["pruned_six_person_checks_present"] = False
        else:
            checks.update(benchmark_pruning_checks(pruning_comparison))
    if rerun_comparison is not None:
        checks["rerun_comparison_passed"] = rerun_comparison.get("passed") is True
        checks.update(prefixed_checks(
            "rerun_", rerun_comparison.get("checks")))
    return {"checks": checks, "passed": all(checks.values())}


def failed_checks(acceptance):
    return [key for key, value in acceptance.get("checks", {}).items() if not value]
