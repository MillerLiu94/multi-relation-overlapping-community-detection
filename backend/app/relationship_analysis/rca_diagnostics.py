"""Validate formal E5 handoffs and build locatable input diagnostics."""

from itertools import combinations

from .catalog import RELATION_TYPES
from .rca_input import issue_affects_type

FORMAL_TYPES = tuple(RELATION_TYPES)
COMPLETE_LABEL = "一輪縮放與候選選取已完成"
INCOMPLETE_LABEL = "輸入不完整"


def comparison_kind(selected_types):
    unique = set(selected_types)
    return "formal" if unique == set(FORMAL_TYPES) and len(selected_types) == len(unique) else "supplementary"


def round_status(kind, completed):
    return {
        "comparison_kind": kind,
        "comparison_label": "正式 E5" if kind == "formal" else "部分類型補充比較",
        "formal_e5": kind == "formal",
        "status": "complete" if completed else "input_incomplete",
        "status_label": COMPLETE_LABEL if completed else INCOMPLETE_LABEL,
        "complete": completed,
        "input_complete": completed,
        "scaling_completed": completed,
        "candidate_selection_completed": completed,
        "rca_rounds": 1,
    }


def normalize_handoff_export(export, dataset_id, version, analysis=None):
    if not isinstance(export, dict):
        raise ValueError("RCA 交接必須是 JSON 物件。")
    if "binary_relations" in export:
        normalized = dict(export)
        binary = normalized.get("binary_relations")
        if isinstance(binary, dict):
            if not isinstance(normalized.get("coverage"), dict) and isinstance(
                    binary.get("coverage"), dict):
                normalized["coverage"] = binary["coverage"]
            if "issues" not in normalized and isinstance(binary.get("issues"), list):
                normalized["issues"] = binary["issues"]
    elif "people" in export and "pairs" in export:
        normalized = {
            "binary_relations": export,
            "coverage": export.get("coverage"),
            "issues": export.get("issues", []),
            "absence_interpretation": export.get("absence_interpretation"),
        }
        for field in ("dataset_id", "data_version", "source_analysis",
                      "rule_version", "strategy_version", "schema_version"):
            if field in export:
                normalized[field] = export[field]
    else:
        raise ValueError("RCA 交接缺少 binary_relations 或 people/pairs。")
    if normalized.get("dataset_id") not in (None, dataset_id):
        raise ValueError("RCA 交接的資料集識別與指定資料集不一致。")
    if normalized.get("data_version") not in (None, version):
        raise ValueError("RCA 交接的資料版本與指定快照不一致。")
    if analysis is not None:
        source = normalized.get("source_analysis")
        source = source if isinstance(source, dict) else {}
        for field in ("rule_version", "strategy_version", "schema_version"):
            actual = normalized.get(field)
            if actual is None:
                actual = source.get(field)
            expected = analysis.get(field)
            if actual is not None and expected is not None and actual != expected:
                raise ValueError(f"RCA 交接的 {field} 與選定分析來源不一致。")
    normalized["dataset_id"] = dataset_id
    normalized["data_version"] = version
    return normalized


def diagnostics(handoff, export):
    binary = handoff["binary_relations"]
    people = sorted(set(binary["people"]))
    coverage = export.get("coverage") if isinstance(export.get("coverage"), dict) else {}
    all_issues = export.get("issues") if isinstance(export.get("issues"), list) else []
    insufficient, unknown = [], []
    for entry in handoff["insufficient_types"]:
        kind, reason = entry["type"], entry["reason"]
        established = {tuple(sorted(pair)) for pair in binary["pairs"].get(kind, [])}
        unknown_pairs = [list(pair) for pair in combinations(people, 2)
                         if tuple(sorted(pair)) not in established]
        relevant = [issue for issue in all_issues if issue_affects_type(issue, kind)]
        item = {
            "type": kind, "reason": reason,
            "coverage": coverage.get(kind),
            "absence_interpretation": binary["absence_interpretation"].get(kind),
            "issues": relevant,
            "unknown_pairs": unknown_pairs,
            "unknown_pair_count": len(unknown_pairs),
        }
        insufficient.append(item)
        unknown.extend({
            "type": kind, "people": pair, "interpretation": "unknown",
            "coverage": item["coverage"], "reason": reason, "issues": relevant,
        } for pair in unknown_pairs)
    affected = [entry["type"] for entry in insufficient]
    reason = None
    if insufficient:
        details = "；".join(
            f"{entry['type']} {entry['reason']}" for entry in insufficient)
        reason = f"{INCOMPLETE_LABEL}，停止候選產生：{details}"
    return {
        "insufficient_types": insufficient,
        "affected_types": affected,
        "unknown_interpretations": unknown,
        "issues": all_issues,
        "reason": reason,
    }
