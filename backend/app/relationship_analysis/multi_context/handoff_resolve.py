"""解析選用方向、反向涵蓋繼承與輸入不完整診斷。"""
from .definitions import (
    CROSS_RELATION_ORDER, PERSON_RELATION_ORDER, direction_descriptor,
)
from .handoff_eval import direction_expected, evaluate_record, transposed_eval
from .handoff_links import (
    default_version, difference_prefix, direct_transpose, relation_records,
)


def _cross_directions(selection, relations, objects, cache):
    selected = selection["selected_directions"]
    for relation in CROSS_RELATION_ORDER:
        descriptors = [item for item in selected if item["relation_type"] == relation]
        if not descriptors:
            continue
        entry = relations.get(relation)
        version = default_version(relation, entry)
        forward_raw, reverse_raw = relation_records(entry)
        forward_desc = direction_descriptor(relation, "forward")
        reverse_desc = direction_descriptor(relation, "reverse")
        expected_forward = direction_expected(objects, forward_desc)
        expected_reverse = direction_expected(objects, reverse_desc)
        forward_eval = None
        if forward_raw is not None:
            forward_eval = evaluate_record(
                forward_raw, forward_desc, *expected_forward,
                default_version=version)
        for descriptor in descriptors:
            if descriptor["direction"] == "forward":
                evaluation = (forward_eval if forward_eval is not None else evaluate_record(
                    None, descriptor, *expected_forward, default_version=version))
            elif reverse_raw is not None:
                reverse_eval = evaluate_record(
                    reverse_raw, descriptor, *expected_reverse,
                    default_version=version)
                if not reverse_eval["complete"] and forward_raw is not None:
                    if direct_transpose(forward_raw, reverse_raw, forward_eval,
                                        reverse_eval, forward_desc, descriptor, objects):
                        evaluation = transposed_eval(forward_eval, descriptor)
                    else:
                        prefix = difference_prefix(
                            forward_eval, reverse_eval, forward_desc, descriptor, objects)
                        reverse_eval["reason"] = prefix + reverse_eval["reason"]
                        evaluation = reverse_eval
                else:
                    evaluation = reverse_eval
            elif forward_eval is not None:
                evaluation = transposed_eval(forward_eval, descriptor)
            else:
                evaluation = evaluate_record(
                    None, descriptor, *expected_reverse, default_version=version)
            cache[descriptor["direction_id"]] = evaluation


def _person_directions(selection, relations, objects, cache):
    selected = selection["selected_directions"]
    for relation in PERSON_RELATION_ORDER:
        for descriptor in (item for item in selected
                           if item["relation_type"] == relation):
            entry = relations.get(relation)
            if entry is not None and not isinstance(entry, dict):
                raise ValueError("人物間分析關係交接必須是 JSON 物件。")
            version = default_version(relation, entry)
            expected = direction_expected(objects, descriptor)
            evaluation = evaluate_record(
                entry, descriptor, *expected, default_version=version)
            cache[descriptor["direction_id"]] = evaluation


def _selected_public(descriptor, evaluation):
    return {
        **{key: descriptor[key] for key in (
            "direction_id", "relation_type", "direction", "source_category",
            "target_category", "symmetric", "label", "predicate")},
        "pair_version": evaluation["version"],
        "coverage": evaluation["coverage"],
        "absence_interpretation": evaluation["absence_interpretation"],
        "input_complete": evaluation["complete"],
        "transpose_inherited": evaluation["transpose_inherited"],
        "coverage_source": evaluation["coverage_source"],
    }


def _diagnostics(selection, cache):
    insufficient, unknown_rows, affected, all_issues = [], [], [], []
    for descriptor in selection["selected_directions"]:
        evaluation = cache[descriptor["direction_id"]]
        all_issues.extend(evaluation["issues"])
        if evaluation["complete"]:
            continue
        affected.append(descriptor["direction_id"])
        insufficient.append({
            **{key: descriptor[key] for key in (
                "direction_id", "relation_type", "direction",
                "source_category", "target_category")},
            "pair_version": evaluation["version"],
            "coverage": evaluation["coverage"],
            "absence_interpretation": evaluation["absence_interpretation"],
            "issues": evaluation["issues"],
            "reason": evaluation["reason"],
            "missing_source_objects": evaluation["missing_source_objects"],
            "missing_target_objects": evaluation["missing_target_objects"],
            "unknown_pairs": evaluation["unknown_pairs"],
            "unknown_pair_count": evaluation["unknown_pair_count"],
            "transpose_inherited": evaluation["transpose_inherited"],
        })
        unknown_rows.extend({
            "direction_id": descriptor["direction_id"],
            "relation_type": descriptor["relation_type"],
            "direction": descriptor["direction"],
            "pair": pair, "interpretation": "unknown",
            "reason": evaluation["reason"],
            "issues": evaluation["affecting_issues"],
        } for pair in evaluation["unknown_pairs"])
    reason = None
    if insufficient:
        details = "；".join(
            f"{item['direction_id']} {item['reason']}" for item in insufficient)
        reason = f"輸入不完整，停止候選產生：{details}"
    return {
        "insufficient_directions": insufficient,
        "affected_directions": affected,
        "unknown_interpretations": unknown_rows,
        "issues": all_issues, "reason": reason,
    }


def resolve_handoffs(handoff, objects, selection):
    handoff = {} if handoff is None else handoff
    if not isinstance(handoff, dict):
        raise ValueError("配對交接必須是 JSON 物件。")
    if "relations" in handoff:
        relations = handoff["relations"]
    elif any(key in handoff for key in (*CROSS_RELATION_ORDER, *PERSON_RELATION_ORDER)):
        relations = handoff
    else:
        relations = {}
    if not isinstance(relations, dict):
        raise ValueError("配對交接的 relations 必須是 JSON 物件。")
    cache = {}
    _cross_directions(selection, relations, objects, cache)
    _person_directions(selection, relations, objects, cache)
    diagnostics = _diagnostics(selection, cache)
    pair_versions, selected_public, resolved = {}, [], []
    for descriptor in selection["selected_directions"]:
        evaluation = cache[descriptor["direction_id"]]
        pair_versions.setdefault(descriptor["relation_type"], {})[
            descriptor["direction"]] = {
                "version": evaluation["version"],
                "coverage": evaluation["coverage"],
                "absence_interpretation": evaluation["absence_interpretation"],
                "complete": evaluation["complete"],
                "transpose_inherited": evaluation["transpose_inherited"],
                "coverage_source": evaluation["coverage_source"],
            }
        selected_public.append(_selected_public(descriptor, evaluation))
        resolved.append({
            **descriptor, "version": evaluation["version"],
            "complete": evaluation["complete"],
            "established_pairs": evaluation["established_pairs"],
        })
    return {
        "status": "complete" if not diagnostics["insufficient_directions"]
                  else "input_incomplete",
        "complete": not diagnostics["insufficient_directions"],
        "reason": diagnostics["reason"],
        "diagnostics": diagnostics, "resolved": resolved,
        "selected_directions": selected_public,
        "pair_versions": pair_versions,
    }
