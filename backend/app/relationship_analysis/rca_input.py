"""Prepare a type-selected binary handoff for relationship concept analysis."""

from urllib.parse import urlsplit

from .catalog import RELATION_TYPES


def prepare_binary_rca_input(export, selected_types, *, include_partial_types=False):
    """Keep coverage diagnostics even when scaling from confirmed partial data."""
    kinds = tuple(RELATION_TYPES)
    selected = list(dict.fromkeys(selected_types))
    if not selected or any(kind not in kinds for kind in selected):
        raise ValueError("請選擇一個以上有效的關係類型（R1–R4）。")

    binary = export.get("binary_relations")
    if not isinstance(binary, dict) or not isinstance(binary.get("pairs"), dict):
        raise ValueError("分析匯出缺少 binary_relations.pairs。")
    people = binary.get("people")
    if not isinstance(people, list) or any(not _is_uri(person) for person in people):
        raise ValueError("分析匯出的 binary_relations.people 必須是有效人物 URI 清單。")
    if not isinstance(export.get("dataset_id"), str) or not isinstance(export.get("data_version"), str):
        raise ValueError("分析匯出缺少資料集或資料版本識別。")

    absence = _absence_interpretation(export, kinds)
    insufficient = [
        {"type": kind, "reason": _reason(export, kind)}
        for kind in selected if absence[kind] == "unknown"
    ]
    pairs = {kind: _valid_pairs(binary["pairs"].get(kind, []), people, kind)
             for kind in selected}
    used = [kind for kind in selected if absence[kind] == 0 or (include_partial_types and pairs[kind])]
    return {
        "format_version": 1,
        "dataset_id": export["dataset_id"],
        "data_version": export["data_version"],
        "selected_types": selected,
        "used_types": used,
        "insufficient_types": insufficient,
        "binary_relations": {
            "people": people,
            "pairs": pairs,
            "symmetric": True,
            "absence_interpretation": {kind: absence[kind] for kind in selected},
        },
    }


def _absence_interpretation(export, kinds):
    coverage = export.get("coverage")
    if not isinstance(coverage, dict):
        coverage = {}
    explicit = export.get("absence_interpretation")
    if not isinstance(explicit, dict):
        explicit = export.get("binary_relations", {}).get("absence_interpretation")
    issues = export.get("issues")
    issues = issues if isinstance(issues, list) else [{"affects": None}]
    return {
        kind: (0 if coverage.get(kind) == "complete" and not _affected(issues, kind)
               and (not isinstance(explicit, dict) or explicit.get(kind) == 0)
               else "unknown")
        for kind in kinds
    }


def _affected(issues, kind):
    return any(issue_affects_type(issue, kind) for issue in issues)


def issue_affects_type(issue, kind):
    affected = issue.get("affects") if isinstance(issue, dict) else None
    return not isinstance(affected, list) or kind in affected


def _reason(export, kind):
    coverage = export.get("coverage")
    state = coverage.get(kind) if isinstance(coverage, dict) else None
    if state != "complete":
        labels = {"not_generated": "尚未生成", "unknown": "涵蓋狀態未知"}
        return f"{labels.get(state, '舊版匯出缺少可確認的涵蓋狀態')}；未列配對維持未知。"
    issues = export.get("issues")
    if isinstance(issues, list) and _affected(issues, kind):
        return "資料問題可能影響此類型；未列配對維持未知。"
    explicit = export.get("absence_interpretation")
    if not isinstance(explicit, dict):
        explicit = export.get("binary_relations", {}).get("absence_interpretation")
    if isinstance(explicit, dict) and explicit.get(kind) == "unknown":
        return "分析匯出將此類型判為資料不足；未列配對維持未知。"
    return "舊版匯出缺少足以確認未列配對為 0 的判讀資訊；未列配對維持未知。"


def _valid_pairs(pairs, people, kind):
    if not isinstance(pairs, list):
        raise ValueError(f"分析匯出的 {kind} 配對必須是清單。")
    known = set(people)
    result = []
    for pair in pairs:
        if (not isinstance(pair, list) or len(pair) != 2
                or any(not _is_uri(person) or person not in known for person in pair)
                or pair[0] == pair[1]):
            raise ValueError(f"分析匯出的 {kind} 配對必須引用不同的有效人物 URI。")
        result.append(pair)
    return result


def _is_uri(value):
    if not isinstance(value, str):
        return False
    try:
        return bool(urlsplit(value).scheme)
    except ValueError:
        return False
