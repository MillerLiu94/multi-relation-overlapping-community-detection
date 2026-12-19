"""核對剪枝紀錄的屬性組合、支持度、門檻與未剪枝概念追溯。"""


def _string_list(value):
    return (
        isinstance(value, list)
        and all(isinstance(item, str) and item for item in value)
        and len(set(value)) == len(value)
    )


def _recompute(matrix, intent):
    columns = matrix.get("columns") if isinstance(matrix, dict) else None
    people = matrix.get("people") if isinstance(matrix, dict) else None
    values = matrix.get("values") if isinstance(matrix, dict) else None
    if not (isinstance(columns, list) and isinstance(people, list)
            and isinstance(values, list)):
        return None
    positions = {name: index for index, name in enumerate(columns)}
    if any(attribute not in positions for attribute in intent):
        return None
    matching = [
        uri for uri, row in zip(people, values)
        if all(row[positions[attribute]] for attribute in intent)
    ]
    return matching


def pruning_record_checks(matrix, records, threshold, unpruned_concepts):
    records = records if isinstance(records, list) else []
    concepts = unpruned_concepts if isinstance(unpruned_concepts, list) else []
    unpruned_by_key = {}
    for concept in concepts:
        if isinstance(concept, dict):
            key = (
                tuple(sorted(concept.get("extent", []))),
                tuple(sorted(concept.get("intent", []))),
            )
            unpruned_by_key[key] = concept.get("id")
    flags = {
        "pruning_records_well_formed": True,
        "pruning_record_supports_match_archived_matrix": True,
        "pruning_record_extents_match_archived_matrix": True,
        "pruning_record_thresholds_equal_minimum_size": True,
        "pruning_record_supports_below_threshold": True,
        "pruning_records_trace_unpruned_concepts": True,
    }
    for record in records:
        if not isinstance(record, dict):
            flags["pruning_records_well_formed"] = False
            continue
        intent = record.get("intent")
        extent = record.get("extent")
        support = record.get("support")
        recorded_threshold = record.get("threshold")
        well_formed = (
            _string_list(intent)
            and _string_list(extent)
            and type(support) is int
            and type(recorded_threshold) is int
        )
        if not well_formed:
            flags["pruning_records_well_formed"] = False
            continue
        matching = _recompute(matrix, intent)
        if matching is None:
            flags["pruning_record_supports_match_archived_matrix"] = False
            flags["pruning_record_extents_match_archived_matrix"] = False
            flags["pruning_records_trace_unpruned_concepts"] = False
            continue
        if support != len(matching):
            flags["pruning_record_supports_match_archived_matrix"] = False
        if sorted(extent) != sorted(matching):
            flags["pruning_record_extents_match_archived_matrix"] = False
        if recorded_threshold != threshold:
            flags["pruning_record_thresholds_equal_minimum_size"] = False
        if not (support < threshold and recorded_threshold == threshold):
            flags["pruning_record_supports_below_threshold"] = False
        key = (tuple(sorted(matching)), tuple(sorted(intent)))
        matched_id = unpruned_by_key.get(key)
        if matched_id is None or record.get("unpruned_concept_id") != matched_id:
            flags["pruning_records_trace_unpruned_concepts"] = False
    low_support_exists = any(
        isinstance(concept, dict)
        and len(concept.get("extent", [])) < threshold
        for concept in concepts
    )
    flags["pruning_records_present"] = bool(records) or not low_support_exists
    if low_support_exists and not records:
        flags["pruning_records_trace_unpruned_concepts"] = False
    return flags
