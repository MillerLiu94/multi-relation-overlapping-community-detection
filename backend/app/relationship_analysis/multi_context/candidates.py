"""依固定點共用的規則抽取人物對照候選與排除診斷。"""
ROUND1_CANDIDATE_LABEL = "一輪對照候選"
FIXED_POINT_CANDIDATE_LABEL = "固定點候選"
CANDIDATE_LABEL = ROUND1_CANDIDATE_LABEL
CANDIDATE_RULE = "intent_has_relation_attribute_and_minimum_size_and_below_population"


def _exclusion_reasons(eligible, has_sources, size, population_size, minimum_size):
    if eligible:
        return []
    reasons = []
    if size >= population_size:
        reasons.append("covers_all_people")
    if size < minimum_size:
        reasons.append("below_minimum_size")
    if not has_sources:
        reasons.append("no_relation_attributes")
    return reasons


def select_candidates(concepts, population_size, minimum_size, relational_columns,
                      candidate_label=CANDIDATE_LABEL, comparison_candidate=True,
                      fixed_point_candidate=False):
    column_by_id = {column["column_id"]: column for column in relational_columns}
    relational_ids = set(column_by_id)
    diagnostics = []
    for concept in concepts:
        attributes = list(concept["attributes"])
        relation_columns = [name for name in attributes if name in relational_ids]
        extent = sorted(concept["objects"])
        eligible = (bool(relation_columns) and len(extent) >= minimum_size
                    and len(extent) < population_size)
        reasons = _exclusion_reasons(
            eligible, bool(relation_columns), len(extent),
            population_size, minimum_size)
        supporting_by_alias = {}
        source_aliases = []
        supporting_pairs = set()
        for column_id in relation_columns:
            for alias in column_by_id[column_id]["aliases"]:
                source_aliases.append(alias["alias_id"])
                per_object = {
                    obj: alias["supporting_pairs_by_object"].get(obj, [])
                    for obj in extent
                }
                supporting_by_alias[alias["alias_id"]] = per_object
                for obj in extent:
                    for pair in per_object[obj]:
                        supporting_pairs.add(tuple(pair))
        entry = {
            "concept_id": concept["id"],
            "extent": extent,
            "intent": attributes,
            "people": extent,
            "relation_columns": relation_columns,
            "relation_attributes": relation_columns,
            "source_aliases": source_aliases,
            "supporting_pairs_by_alias": supporting_by_alias,
            "supporting_pairs": [list(pair) for pair in sorted(supporting_pairs)],
            "eligible": eligible,
            "exclusion_reason": reasons[0] if reasons else None,
            "exclusion_reasons": reasons,
        }
        if eligible:
            entry["candidate_label"] = candidate_label
            if comparison_candidate:
                entry["comparison_candidate"] = True
            if fixed_point_candidate:
                entry["fixed_point_candidate"] = True
        diagnostics.append(entry)
    return {
        "candidates": [item for item in diagnostics if item["eligible"]],
        "excluded_concepts": [item for item in diagnostics if not item["eligible"]],
        "diagnostics": diagnostics,
        "candidate_label": candidate_label,
        "candidate_rule": CANDIDATE_RULE,
    }
