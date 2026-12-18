"""提高輪數上限重跑紀錄的驗收檢查。"""
import json
from pathlib import Path

from app.relationship_analysis.multi_context.statuses import LIMIT_REACHED
from three_context_rerun_record import file_sha256


def _names_tuple(uris):
    return tuple(sorted(uri.rsplit("/", 1)[-1] for uri in uris))


def _resolve_pointer(document, pointer):
    value = document
    for part in pointer.strip("/").split("/"):
        if not part:
            continue
        value = value[int(part)] if part.isdigit() else value[part]
    return value


def _source_checks(reference, basis, source_dir, run_dir):
    source_path = (Path(run_dir) / reference["result_path"]).resolve()
    expected_source = (Path(source_dir) / "result.json").resolve()
    intact = (
        source_path == expected_source and source_path.is_file()
        and file_sha256(source_path) == reference["result_sha256"]
        == basis["source_record"]["result_sha256"])
    if not intact:
        return False
    loaded = json.loads(source_path.read_text(encoding="utf-8"))
    source_case = (loaded.get("cases") or {}).get(reference["case"]) or {}
    original = source_case.get("result") or {}
    rows = reference["rounds"]
    original_rounds = original.get("rounds") or []
    return (
        loaded.get("run_id") == reference["run_id"]
        and original.get("status") == LIMIT_REACHED
        and original.get("max_rounds") == reference["max_rounds"]
        and len(original_rounds) == len(rows)
        and all(
            row["round"] == original_rounds[index]["round"]
            and _resolve_pointer(loaded, row["pointer"])
            == original_rounds[index]
            for index, row in enumerate(rows)))


def rerun_acceptance_checks(case, basis, reference, source_dir, run_dir):
    result = case["result"]
    checks = {}
    fixed_fields = (
        "dataset_id", "data_version", "objects", "formal_contexts",
        "initial_lattices", "initial_lattice_id", "inference_source")
    checks["retrieved_fixed_inputs_and_inference_equal"] = (
        all(result.get(field) == basis[field] for field in fixed_fields)
        and case["inputs"] == basis["inputs"])
    direction_fields = (
        "selected_directions", "pair_versions", "diagnostics", "reason")
    checks["retrieved_directions_versions_and_coverage_equal"] = all(
        result.get(field) == basis[field] for field in direction_fields)
    checks["selection_minimum_size_and_candidate_rule_preserved"] = (
        case["selection"] == basis["selection"]
        and case["minimum_size"] == basis["minimum_size"]
        and result["minimum_size"] == basis["minimum_size"]
        and result["candidate_rule"] == basis["candidate_rule"]
        and result["scaling_rule"] == basis["scaling_rule"])
    checks["only_max_rounds_adjusted"] = (
        type(case["max_rounds"]) is int
        and basis["max_rounds"] < case["max_rounds"] == result["max_rounds"]
        and reference["max_rounds"] == basis["max_rounds"])
    initial = basis["initial_lattices"]
    rounds = result["rounds"]
    original_rounds = basis["original_rounds"]
    checks["rerun_recomputed_from_round_zero"] = bool(rounds) and (
        rounds[0]["input_round"] == 0
        and rounds[0]["input_lattice_ids"] == {
            category: lattice["id"] for category, lattice in initial.items()}
        and rounds[0]["input_lattice_versions"] == {
            category: lattice["version"] for category, lattice in initial.items()}
        and len(rounds) >= len(original_rounds)
        and rounds[:len(original_rounds)] == original_rounds)
    candidates = result["candidates"]
    checks["new_record_reaches_fixed_point_round_five_with_unique_pqr"] = (
        result["status"] == "fixed_point"
        and result["fixed_point_reached"] is True
        and result["fixed_point_round"] == 5
        and len(rounds) == 5
        and rounds[4]["fixed_point_detected"] is True
        and len(candidates) == 1
        and _names_tuple(candidates[0]["extent"]) == ("P", "Q", "R")
        and candidates[0]["candidate_label"] == "固定點候選"
        and candidates[0].get("fixed_point_candidate") is True)
    checks["source_reference_resolves_and_original_record_intact"] = (
        _source_checks(reference, basis, source_dir, run_dir))
    return checks
