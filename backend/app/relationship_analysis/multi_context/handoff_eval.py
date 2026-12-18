"""判定單一關係方向的配對涵蓋、未知配對與可繼承的反向判讀。"""
from .handoff_parse import parse_record


def direction_expected(objects, descriptor):
    return (sorted(objects[descriptor["source_category"]]),
            sorted(objects[descriptor["target_category"]]))


def expected_oriented_keys(descriptor, source, target):
    if descriptor["symmetric"]:
        return [(first, second) for first in source for second in target
                if first != second]
    return [(first, second) for first in source for second in target]


def diagnostic_pairs(descriptor, source, target):
    if descriptor["symmetric"]:
        return [[first, second] for index, first in enumerate(source)
                for second in source[index + 1:]]
    return [[first, second] for first in source for second in target]


def _base_eval(descriptor, default_version):
    return {
        "direction_id": descriptor["direction_id"],
        "relation_type": descriptor["relation_type"],
        "direction": descriptor["direction"],
        "source_category": descriptor["source_category"],
        "target_category": descriptor["target_category"],
        "symmetric": descriptor["symmetric"],
        "version": default_version,
        "complete": False, "reason": "缺少此方向的配對交接。",
        "coverage": None, "absence_interpretation": None,
        "issues": [], "affecting_issues": [],
        "declared_source_scope": None, "declared_target_scope": None,
        "missing_source_objects": [], "missing_target_objects": [],
        "established_pairs": [], "unknown_pairs": [],
        "unknown_pair_count": 0, "full_explicit": False,
        "transpose_inherited": False, "coverage_source": "own",
    }


def _unknown_pairs(descriptor, source, target, statuses,
                   coverage_raw, absence_zero, declared_source, declared_target,
                   affecting):
    pairs = []
    for first, second in diagnostic_pairs(descriptor, source, target):
        key = (first, second) if not descriptor["symmetric"] else None
        status = statuses.get(key if key is not None else (first, second))
        if status == 1:
            continue
        explicit_zero = status == 0
        if explicit_zero:
            continue
        if affecting:
            pairs.append([first, second])
            continue
        in_sparse_scope = (
            coverage_raw == "complete" and absence_zero
            and declared_source is not None and declared_target is not None
            and first in declared_source and second in declared_target
            and (not descriptor["symmetric"] or (
                first in declared_target and second in declared_source))
        )
        if not (explicit_zero or in_sparse_scope):
            pairs.append([first, second])
    return pairs


def evaluate_record(record, descriptor, expected_source, expected_target, default_version=None):
    if record is None:
        result = _base_eval(descriptor, default_version)
        result["unknown_pairs"] = diagnostic_pairs(descriptor, expected_source, expected_target)
        result["unknown_pair_count"] = len(result["unknown_pairs"])
        return result
    parsed = parse_record(record, descriptor, expected_source, expected_target)
    statuses = parsed["statuses"]
    oriented = expected_oriented_keys(descriptor, expected_source, expected_target)
    full_explicit = all(statuses.get(key) in (0, 1) for key in oriented)
    unknown_explicit = any(value == "unknown" for value in statuses.values())
    coverage_raw = parsed["coverage"]
    absence_raw = parsed["absence_interpretation"]
    absence_zero = type(absence_raw) is int and absence_raw == 0
    declared_source, declared_target = parsed["source_scope"], parsed["target_scope"]
    missing_source = sorted(set(expected_source) - set(declared_source)) \
        if declared_source is not None else []
    missing_target = sorted(set(expected_target) - set(declared_target)) \
        if declared_target is not None else []
    scope_complete = (declared_source is not None and declared_target is not None
                      and not missing_source and not missing_target)
    scope_bad = bool(missing_source or missing_target)
    affecting = parsed["affecting_issues"]
    complete, reason = False, None
    if affecting:
        reason = "資料問題可能影響此方向；未列配對維持未知。"
    elif unknown_explicit:
        reason = "交接含有未知判讀；未列配對維持未知。"
    elif scope_bad:
        reason = "交接宣告的物件範圍未完整涵蓋此方向兩端；未列配對維持未知。"
    else:
        dense_ok = full_explicit and coverage_raw in (None, "complete")
        sparse_ok = coverage_raw == "complete" and absence_zero and scope_complete
        if dense_ok or sparse_ok:
            complete, reason = True, None
        elif coverage_raw not in (None, "complete"):
            labels = {"not_generated": "尚未生成", "unknown": "涵蓋狀態未知"}
            text = labels.get(coverage_raw, f"涵蓋狀態為 {coverage_raw}")
            reason = f"{text}；未列配對維持未知。"
        elif coverage_raw == "complete" and not absence_zero:
            reason = "稀疏交接缺少未列配對為 0 的缺席語意；未列配對維持未知。"
        elif coverage_raw == "complete" and absence_zero and not scope_complete:
            reason = "稀疏交接未完整涵蓋此方向兩端的物件範圍；未列配對維持未知。"
        else:
            reason = "交接缺少可確認的涵蓋狀態或未列配對為 0 的語意；未列配對維持未知。"
    established = sorted(
        [[first, second] for (first, second), value in statuses.items() if value == 1])
    unknown = [] if complete else _unknown_pairs(
        descriptor, expected_source, expected_target, statuses,
        coverage_raw, absence_zero, declared_source, declared_target, affecting)
    return {
        **_base_eval(descriptor, parsed["version"] if parsed["version"] is not None
                     else default_version),
        "complete": complete, "reason": reason,
        "coverage": coverage_raw, "absence_interpretation": absence_raw,
        "issues": parsed["issues"], "affecting_issues": affecting,
        "declared_source_scope": declared_source,
        "declared_target_scope": declared_target,
        "missing_source_objects": missing_source,
        "missing_target_objects": missing_target,
        "established_pairs": established,
        "unknown_pairs": unknown, "unknown_pair_count": len(unknown),
        "full_explicit": full_explicit,
    }


def transposed_eval(forward, reverse_descriptor):
    established = sorted([[target, source] for source, target in forward["established_pairs"]])
    unknown = sorted([[target, source] for source, target in forward["unknown_pairs"]])
    reason = (None if forward["complete"]
              else f"反向沿用正向涵蓋判定：{forward['reason']}")
    return {
        **{key: value for key, value in forward.items()
           if key not in ("source_category", "target_category", "symmetric")},
        "direction_id": reverse_descriptor["direction_id"],
        "relation_type": reverse_descriptor["relation_type"],
        "direction": reverse_descriptor["direction"],
        "source_category": reverse_descriptor["source_category"],
        "target_category": reverse_descriptor["target_category"],
        "symmetric": reverse_descriptor["symmetric"],
        "declared_source_scope": forward["declared_target_scope"],
        "declared_target_scope": forward["declared_source_scope"],
        "missing_source_objects": forward["missing_target_objects"],
        "missing_target_objects": forward["missing_source_objects"],
        "established_pairs": established, "unknown_pairs": unknown,
        "unknown_pair_count": len(unknown),
        "complete": forward["complete"], "reason": reason,
        "transpose_inherited": True, "coverage_source": "transposed_forward",
    }
