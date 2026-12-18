"""第 1 輪與固定點對照產物的共用基礎、兩側與狀態驗收檢查。"""
from app.relationship_analysis.multi_context.statuses import (
    CANDIDATE_STATUS_LABELS, CHANGED, COMPARABLE, COMPARABLE_LABEL,
    FIXED_POINT, FIXED_POINT_LABEL, LIMIT_LABEL, LIMIT_REACHED,
    NOT_COMPARABLE, NOT_COMPARABLE_LABEL, UNCHANGED,
)
from three_context_comparison_cases import comparison_case_checks


def _basis_matches(result, comparison):
    basis = comparison.get("basis") or {}
    return all(
        basis.get(field) == result.get(field)
        for field in (
            "dataset_id", "data_version", "objects", "initial_lattice_id",
            "initial_lattices", "selected_directions", "pair_versions",
            "candidate_rule", "minimum_size"))


def _sources_match(record, side):
    if record is None:
        return side.get("sources") is None
    return side.get("sources") == {
        "contexts": record["contexts"], "aliases": record["aliases"]}


def _side_checks(result, comparison):
    round1 = comparison["round1"]
    fixed = comparison["fixed_point"]
    diff = comparison["candidates"]
    round1_ok = (
        round1["round"] == 1
        and round1["candidate_label"] == "一輪對照候選"
        and round1["lattices"] == result["round1"]["lattices"]
        and round1["candidates"] == result["round1"]["candidates"]
        and set(round1["lattices"]) == set(result["objects"])
        and _sources_match(result["rounds"][0], round1))
    if result["fixed_point_reached"]:
        record = result["rounds"][result["fixed_point_round"] - 1]
        fixed_ok = (
            fixed["round"] == result["fixed_point_round"]
            and fixed["status"] == FIXED_POINT
            and fixed["status_label"]
            == result["fixed_point"]["status_label"] == FIXED_POINT_LABEL
            and fixed["candidate_label"] == "固定點候選"
            and fixed["lattices"] == result["fixed_point"]["lattices"]
            and fixed["candidates"] == result["fixed_point"]["candidates"]
            and _sources_match(record, fixed)
            and comparison["status"] == COMPARABLE
            and comparison["status_label"] == COMPARABLE_LABEL
            and comparison["comparable"] is True
            and diff["status"] in (CHANGED, UNCHANGED)
            and diff["comparable"] is True
            and diff["status_label"]
            == CANDIDATE_STATUS_LABELS[diff["status"]]
            and comparison["diagnostics"] is None)
    else:
        diagnostics = comparison.get("diagnostics") or {}
        rows = diagnostics.get("rounds") or []
        fixed_ok = (
            result["status"] == LIMIT_REACHED
            and fixed["status"] == result["status"]
            and fixed["status_label"]
            == result["fixed_point"]["status_label"] == LIMIT_LABEL
            and fixed["candidate_label"] == "固定點候選"
            and fixed["lattices"] is None and fixed["candidates"] == []
            and fixed["sources"] is None
            and comparison["status"] == NOT_COMPARABLE
            and comparison["status_label"] == NOT_COMPARABLE_LABEL
            and comparison["comparable"] is False
            and diff["status"] == NOT_COMPARABLE
            and diff["status_label"] == NOT_COMPARABLE_LABEL
            and diff["added"] == diff["removed"] == diff["same_members"] == []
            and round1["candidates"] == result["round1"]["candidates"]
            and diagnostics.get("source_path") == "rounds"
            and diagnostics.get("rounds_executed")
            == result["rounds_executed"] == len(rows)
            and all(
                row["round"] == record["round"]
                and row["result_path"] == f"rounds/{index}"
                and row["lattice_versions"] == record["lattice_versions"]
                and row["fixed_point_detected"]
                == record["fixed_point_detected"]
                for index, (row, record) in enumerate(
                    zip(rows, result["rounds"]))))
    return round1_ok, fixed_ok


def _counts_match(comparison):
    diff = comparison["candidates"]
    counts = diff["counts"]
    same = diff["same_members"]
    return (
        counts["round1_candidates"]
        == len(comparison["round1"]["candidates"])
        and counts["added"] == len(diff["added"])
        and counts["removed"] == len(diff["removed"])
        and counts["same_members"] == len(same)
        and counts["same_members_evidence_changed"]
        == sum(1 for item in same if item["evidence_changed"])
        and (not comparison["comparable"]
             or counts["fixed_point_candidates"]
             == len(comparison["fixed_point"]["candidates"])))


def comparison_acceptance_checks(cases):
    checks = {}
    for key, case in cases.items():
        result = case["result"]
        if not result.get("rounds"):
            continue
        comparison = result.get("round_comparison") or {}
        round1_ok, fixed_ok = (
            _side_checks(result, comparison) if comparison
            else (False, False))
        checks[f"{key}_round_comparison_basis_sides_and_status"] = (
            bool(comparison)
            and _basis_matches(result, comparison)
            and round1_ok and fixed_ok
            and _counts_match(comparison))
    checks.update(comparison_case_checks(cases))
    return {"checks": checks, "passed": all(checks.values())}
