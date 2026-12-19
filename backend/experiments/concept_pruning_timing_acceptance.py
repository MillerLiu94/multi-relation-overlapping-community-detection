"""10 對交替計時量測、結果核對與重跑的整體驗收。"""
from concept_pruning_compare import compare_rerun
from concept_pruning_comparison import build_pruning_comparison
from concept_pruning_context import read_json
from concept_pruning_report import acceptance_checks
from concept_pruning_shared import prefixed_checks
from concept_pruning_timing_checks import measurement_checks
from concept_pruning_timing_inputs import rerun_comparison as compare_timing_rerun
from concept_pruning_timing_reference_checks import (
    path_record_valid, reference_checks, resolve_path,
)
from experiment_common import dict_or_empty


def _load_record(record):
    if not path_record_valid(record):
        return None
    try:
        return read_json(resolve_path(record["path"]))
    except (KeyError, OSError, TypeError, ValueError):
        return None


def _version_checks(context, result):
    versions = dict_or_empty(result.get("versions"))
    settings = dict_or_empty(context.get("settings"))
    distance = dict_or_empty(context.get("distance"))
    return {
        "recorded_versions_match_context": (
            versions.get("enumerator_version")
            == settings.get("enumerator_version")
            and versions.get("candidate_clustering_version")
            == distance.get("candidate_clustering_version")
            and versions.get("candidate_clustering_rule")
            == distance.get("candidate_clustering_rule")
            and versions.get("clustering_algorithm_version")
            == distance.get("algorithm_version")
        ),
    }


def _recomputed_comparisons(context, result, groups):
    verification = dict_or_empty(result.get("verification"))
    stored_pruning = dict_or_empty(verification.get("pruning_comparison"))
    stored_baseline = dict_or_empty(verification.get("baseline_comparison"))
    try:
        pruning = build_pruning_comparison(
            context, groups, context_record=dict_or_empty(result.get("context")))
    except (AttributeError, KeyError, TypeError, ValueError):
        pruning = {}
    unpruned = dict_or_empty(groups.get("unpruned"))
    baseline_result = _load_record(
        dict_or_empty(result.get("references")).get("unpruned_result"))
    try:
        baseline = (
            compare_rerun(
                baseline_result, unpruned, pruning_comparison=pruning)
            if isinstance(baseline_result, dict) else {})
    except (AttributeError, KeyError, TypeError, ValueError):
        baseline = {}
    checks = {
        "verification_pruning_comparison_passed": (
            pruning.get("passed") is True
            and stored_pruning.get("passed") is True),
        "verification_baseline_comparison_passed": (
            baseline.get("passed") is True
            and stored_baseline.get("passed") is True),
    }
    checks.update(prefixed_checks("baseline_", baseline.get("checks")))
    return pruning, checks


def _rerun_checks(result, groups):
    rerun = result.get("rerun_comparison")
    source_record = result.get("source_record")
    if not isinstance(rerun, dict) and not isinstance(source_record, dict):
        return {}
    source_record = dict_or_empty(source_record)
    source_result = _load_record(source_record.get("result"))
    checks = {
        "rerun_source_result_matches_file": path_record_valid(
            source_record.get("result")),
        "rerun_source_context_matches_file": path_record_valid(
            source_record.get("context")),
        "rerun_source_run_matches": (
            isinstance(source_result, dict)
            and source_record.get("run_id") == source_result.get("run_id")),
    }
    computed = {}
    if isinstance(source_result, dict):
        try:
            computed = compare_timing_rerun(
                source_result, groups, dict_or_empty(result.get("context")),
                dict_or_empty(result.get("references")),
                dict_or_empty(result.get("measurement")))
        except (AttributeError, KeyError, TypeError, ValueError):
            computed = {}
    checks["rerun_comparison_passed"] = (
        computed.get("passed") is True
        and dict_or_empty(rerun).get("passed") is True)
    checks.update(prefixed_checks("rerun_", computed.get("checks")))
    return checks


def timing_acceptance_checks(context, result):
    result = dict_or_empty(result)
    verification = dict_or_empty(result.get("verification"))
    stored_pruning = dict_or_empty(
        verification.get("pruning_comparison"))
    groups = dict_or_empty(stored_pruning.get("groups"))
    unpruned = dict_or_empty(groups.get("unpruned"))
    pruning_comparison, comparison_checks = _recomputed_comparisons(
        context, result, groups)
    base = acceptance_checks(
        context, unpruned, pruning_comparison=pruning_comparison)
    checks = dict(base.get("checks") or {})
    checks.update(comparison_checks)
    checks.update(measurement_checks(result))
    checks.update(reference_checks(result))
    checks.update(_version_checks(context, result))
    checks.update(_rerun_checks(result, groups))
    return {"checks": checks, "passed": all(checks.values())}
