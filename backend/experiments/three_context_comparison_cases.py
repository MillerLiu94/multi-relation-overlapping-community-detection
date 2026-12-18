"""第 1 輪與固定點對照的案例專屬驗收檢查。"""
from app.relationship_analysis.multi_context.statuses import (
    CANDIDATE_STATUS_LABELS, CHANGED, LIMIT_LABEL, NOT_COMPARABLE,
    NOT_COMPARABLE_LABEL, UNCHANGED,
)
from three_context_case_specs import (
    FIXED_POINT_CASE, LIMIT_FOUR_CASE, MEMBERSHIP_OFF_ROUNDS_CASE,
    SAME_MEMBERS_CASE,
)
from three_context_rounds_checks import names_tuple


def _fixed_point_added_pqr_ok(comparison):
    diff = comparison["candidates"]
    added = diff["added"]
    return (
        comparison["comparable"] is True and len(added) == 1
        and names_tuple(added[0]["people"]) == ("P", "Q", "R")
        and added[0]["candidate_label"] == "固定點候選"
        and diff["removed"] == [] and diff["same_members"] == []
        and diff["status"] == CHANGED)


def _limit_four_not_comparable_ok(result, comparison):
    return (
        comparison["status_label"] == NOT_COMPARABLE_LABEL
        and comparison["fixed_point"]["status_label"] == LIMIT_LABEL
        and comparison["round1"]["candidates"]
        == result["round1"]["candidates"] == []
        and comparison["candidates"]["status"] == NOT_COMPARABLE
        and comparison["candidates"]["status_label"] == NOT_COMPARABLE_LABEL
        and len(comparison["diagnostics"]["rounds"]) == 4)


def _same_members_evidence_report_ok(comparison):
    entries = comparison["candidates"]["same_members"]
    entry = next((
        item for item in entries
        if names_tuple(item["people"]) == ("P", "Q", "R")), None)
    if entry is None:
        return False
    added_aliases = entry["source_aliases"]["added"]
    pair_changes = entry["supporting_pairs_by_alias"]
    intent = entry.get("intent") or {}
    return (
        entry["members_same"] is True
        and entry["evidence_changed"] is True
        and set(intent) >= {
            "round1", "fixed_point", "added", "removed",
            "unchanged", "changed"}
        and entry["source_aliases"]["changed"] is True
        and bool(added_aliases)
        and all(
            alias_id in pair_changes
            and pair_changes[alias_id]["changed"]
            and bool(pair_changes[alias_id]["added"])
            for alias_id in added_aliases)
        and comparison["candidates"]["status"] == CHANGED)


def _membership_off_unchanged_ok(result, comparison):
    diff = comparison["candidates"]
    return (
        comparison["comparable"] is True
        and result["fixed_point_reached"] is True
        and comparison["round1"]["candidates"]
        == comparison["fixed_point"]["candidates"] == []
        and diff["status"] == UNCHANGED
        and diff["status_label"] == CANDIDATE_STATUS_LABELS[UNCHANGED]
        and diff["added"] == diff["removed"] == diff["same_members"] == [])


def comparison_case_checks(cases):
    checks = {}
    fixed = cases[FIXED_POINT_CASE]["result"]["round_comparison"]
    checks["fixed_point_comparison_added_pqr"] = (
        _fixed_point_added_pqr_ok(fixed))
    limit_result = cases[LIMIT_FOUR_CASE]["result"]
    checks["limit_four_comparison_not_comparable_with_round_diagnostics"] = (
        _limit_four_not_comparable_ok(
            limit_result, limit_result["round_comparison"]))
    same = cases.get(SAME_MEMBERS_CASE)
    checks["same_members_comparison_reports_evidence_changes"] = bool(
        same and _same_members_evidence_report_ok(
            same["result"]["round_comparison"]))
    off = cases[MEMBERSHIP_OFF_ROUNDS_CASE]["result"]
    checks["membership_off_comparison_unchanged_empty"] = (
        _membership_off_unchanged_ok(off, off["round_comparison"]))
    return checks
