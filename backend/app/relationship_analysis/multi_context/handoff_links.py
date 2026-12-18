"""準備方向紀錄的預設版本、正向與反向連結及直接轉置判斷。"""
from .handoff_eval import direction_expected
from .handoff_parse import merge_record, parse_record
from .versions import content_version


def default_version(relation_type, entry):
    if entry is None:
        return None
    if isinstance(entry, dict):
        if entry.get("version"):
            return entry["version"]
        for name in ("forward", "reverse"):
            record = entry.get(name)
            if isinstance(record, dict) and record.get("version"):
                return record["version"]
    return content_version("pairs-v1-", {"relation_type": relation_type, "entry": entry})


def relation_records(entry):
    if entry is None:
        return None, None
    if not isinstance(entry, dict):
        raise ValueError("關係配對交接必須是 JSON 物件。")
    if "forward" in entry or "reverse" in entry:
        forward = entry.get("forward")
        reverse = entry.get("reverse")
        if forward is not None and not isinstance(forward, dict):
            raise ValueError("正向配對交接必須是 JSON 物件。")
        if reverse is not None and not isinstance(reverse, dict):
            raise ValueError("反向配對交接必須是 JSON 物件。")
        return (merge_record(entry, forward) if forward is not None else None,
                merge_record(entry, reverse) if reverse is not None else None)
    return dict(entry), None


def effective_scope(descriptor, evaluation, objects):
    source = evaluation["declared_source_scope"]
    target = evaluation["declared_target_scope"]
    return (set(source if source is not None else objects[descriptor["source_category"]]),
            set(target if target is not None else objects[descriptor["target_category"]]))


def direct_transpose(forward_raw, reverse_raw, forward_eval, reverse_eval,
                     forward_desc, reverse_desc, objects):
    if forward_eval["version"] != reverse_eval["version"]:
        return False
    forward_source, forward_target = effective_scope(forward_desc, forward_eval, objects)
    reverse_source, reverse_target = effective_scope(reverse_desc, reverse_eval, objects)
    if reverse_source != forward_target or reverse_target != forward_source:
        return False
    expected_forward = direction_expected(objects, forward_desc)
    expected_reverse = direction_expected(objects, reverse_desc)
    forward_statuses = parse_record(
        forward_raw, forward_desc, *expected_forward)["statuses"]
    reverse_statuses = parse_record(
        reverse_raw, reverse_desc, *expected_reverse)["statuses"]
    transposed = {(target, source): value
                  for (source, target), value in reverse_statuses.items()}
    return forward_statuses == transposed


def difference_prefix(forward_eval, reverse_eval, forward_desc, reverse_desc, objects):
    differences = []
    if forward_eval["version"] != reverse_eval["version"]:
        differences.append("版本不同")
    forward_source, forward_target = effective_scope(forward_desc, forward_eval, objects)
    reverse_source, reverse_target = effective_scope(reverse_desc, reverse_eval, objects)
    if reverse_source != forward_target or reverse_target != forward_source:
        differences.append("物件範圍不同")
    if not differences:
        return ""
    return f"反向與正向{'、'.join(differences)}，須有自己的涵蓋判讀；"
