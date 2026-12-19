"""計時入口的相關結果載入、封存參照與重跑比對。"""
from pathlib import Path

from concept_pruning_context import file_sha256, read_json
from concept_pruning_groups import GROUP_NAMES
from concept_pruning_result_checks import compare_rerun_groups
from concept_pruning_timing_pipeline import COUNT_FIELDS
from concept_pruning_timing_reference_checks import resolve_path


def is_timing_result(value):
    return (
        isinstance(value, dict)
        and isinstance(value.get("measurement"), dict)
        and isinstance(value.get("verification"), dict)
    )


def resolve_record_path(record):
    path_text = record.get("path") if isinstance(record, dict) else None
    if not isinstance(path_text, str) or not path_text:
        return None
    return resolve_path(path_text)


def _source_baseline(source_result, baseline_result_path):
    source_reference = (
        (source_result.get("references") or {}).get("unpruned_result") or {})
    baseline_path = resolve_record_path(source_reference)
    if baseline_result_path is not None:
        baseline_path = Path(baseline_result_path).resolve()
        if source_reference.get("sha256") and (
                file_sha256(baseline_path) != source_reference["sha256"]):
            raise ValueError("指定未剪枝結果與原量測參照雜湊不一致。")
    if baseline_path is None or not baseline_path.is_file():
        raise FileNotFoundError("找不到原量測參照的未剪枝結果。")
    expected_sha = source_reference.get("sha256")
    if expected_sha and file_sha256(baseline_path) != expected_sha:
        raise ValueError("未剪枝結果雜湊與原量測參照不一致。")
    return baseline_path, read_json(baseline_path)


def _initial_baseline(result_path, sibling, baseline_result_path):
    if baseline_result_path is not None:
        baseline_path = Path(baseline_result_path).resolve()
        return baseline_path, read_json(baseline_path)
    if isinstance(sibling, dict) and "pruning_comparison" in sibling:
        return result_path, sibling
    raise FileNotFoundError("找不到可連回的未剪枝基準結果。")


def load_related(context_path, baseline_result_path):
    source_result_path = context_path.parent / "result.json"
    sibling = (
        read_json(source_result_path) if source_result_path.is_file() else None)
    if is_timing_result(sibling):
        baseline_path, baseline_result = _source_baseline(
            sibling, baseline_result_path)
        source_result = sibling
    else:
        baseline_path, baseline_result = _initial_baseline(
            source_result_path, sibling, baseline_result_path)
        source_result = None
    if not isinstance(baseline_result, dict):
        raise ValueError("未剪枝基準結果格式不正確。")
    return source_result, baseline_result, baseline_path


def pruning_records_payload(run_id, context, groups):
    enumeration = groups["pruned"]["enumeration"]
    return {
        "run_id": run_id,
        "threshold": context["distance"]["minimum_size"],
        "counts": enumeration["counts"],
        "records": enumeration["pruning_records"],
    }


def _expected_counts(groups):
    if not isinstance(groups, dict):
        return None
    expected = {}
    for group in GROUP_NAMES:
        enumeration = (groups.get(group) or {}).get("enumeration")
        counts = (
            enumeration.get("counts") if isinstance(enumeration, dict) else None)
        if not isinstance(counts, dict) or not all(
                type(counts.get(field)) is int for field in COUNT_FIELDS):
            return None
        expected[group] = {
            field: counts[field] for field in COUNT_FIELDS}
    return expected


def measurement_counts_match_groups(measurement, groups):
    expected = _expected_counts(groups)
    if expected is None or not isinstance(measurement, dict):
        return False
    pairs = measurement.get("pairs")
    if not isinstance(pairs, list) or not pairs:
        return False
    warmup = measurement.get("warmup")
    if not isinstance(warmup, dict) or not isinstance(
            warmup.get("runs"), dict):
        return False
    batches = [warmup["runs"]]
    for pair in pairs:
        if not isinstance(pair, dict) or not isinstance(
                pair.get("runs"), dict):
            return False
        batches.append(pair["runs"])
    for runs in batches:
        for group in GROUP_NAMES:
            run = runs.get(group)
            if not isinstance(run, dict) or run.get("counts") != expected[group]:
                return False
    return True


def rerun_comparison(source_result, groups, context_record_value, references,
                     current_measurement):
    source_verification = source_result.get("verification") or {}
    source_comparison = source_verification.get("pruning_comparison") or {}
    source_groups = source_comparison.get("groups")
    checks = compare_rerun_groups(source_groups, groups)
    checks["source_acceptance_passed"] = (
        isinstance(source_result.get("acceptance"), dict)
        and source_result["acceptance"].get("passed") is True)
    checks["source_measurement_counts_match_results"] = (
        measurement_counts_match_groups(
            source_result.get("measurement"), source_groups))
    checks["measurement_counts_match_source_results"] = (
        measurement_counts_match_groups(current_measurement, source_groups))
    checks["source_context_matches"] = (
        (source_result.get("context") or {}).get("sha256")
        == context_record_value.get("sha256"))
    source_reference = (
        (source_result.get("references") or {}).get("unpruned_result") or {})
    checks["source_unpruned_result_matches"] = (
        source_reference.get("sha256")
        == references["unpruned_result"].get("sha256"))
    return {
        "source_run_id": source_result.get("run_id"),
        "checks": checks,
        "passed": all(checks.values()),
    }
