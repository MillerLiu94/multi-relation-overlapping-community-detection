"""Compare RCA concepts, candidates, support pairs, and pair interpretations across stages."""
from .catalog import RELATION_TYPES
def _not_comparable(reason, **extra):
    return {"status": "not_comparable", "reason": reason, **extra}
def _compare_concepts(before_rca, after_rca):
    try:
        before = _concept_signatures(before_rca)
        after = _concept_signatures(after_rca)
    except ValueError:
        return _not_comparable("缺少或無效的重算概念輸入。", added=[], removed=[],
                               previous_count=None, current_count=None)
    added = sorted(after - before)
    removed = sorted(before - after)
    return {
        "status": "changed" if added or removed else "unchanged", "reason": None,
        "previous_count": len(before), "current_count": len(after),
        "added": [_concept_row(item) for item in added],
        "removed": [_concept_row(item) for item in removed],
    }
def _concept_signatures(rca):
    if (not isinstance(rca, dict) or not isinstance(rca.get("scaled_concepts"), list)
            or not rca["scaled_concepts"]):
        raise ValueError
    result = set()
    for row in rca["scaled_concepts"]:
        if not isinstance(row, dict):
            raise ValueError
        objects, attributes = row.get("objects"), row.get("attributes")
        if (not isinstance(objects, list) or not isinstance(attributes, list)
                or any(not isinstance(item, str) for item in objects + attributes)):
            raise ValueError
        result.add((tuple(sorted(objects)), tuple(sorted(attributes))))
    return result
def _concept_row(item):
    return {"extent": list(item[0]), "intent": list(item[1])}
def _compare_candidates(before_rca, after_rca):
    try:
        before = _candidate_signatures(before_rca)
        after = _candidate_signatures(after_rca)
    except ValueError:
        return _not_comparable("缺少或無效的候選成員輸入。", added=[], removed=[],
                               previous_count=None, current_count=None)
    added = sorted(after - before)
    removed = sorted(before - after)
    return {
        "status": "changed" if added or removed else "unchanged", "reason": None,
        "previous_count": len(before), "current_count": len(after),
        "added": [list(item) for item in added],
        "removed": [list(item) for item in removed],
    }
def _candidate_signatures(rca):
    if not isinstance(rca, dict) or not isinstance(rca.get("candidates"), list):
        raise ValueError
    result = set()
    for row in rca["candidates"]:
        if (not isinstance(row, dict) or not isinstance(row.get("people"), list)
                or any(not isinstance(item, str) for item in row["people"])):
            raise ValueError
        result.add(tuple(sorted(row["people"])))
    return result
def _supporting_maps(rca):
    if (not isinstance(rca, dict) or not isinstance(rca.get("relation_attributes"), list)
            or not rca["relation_attributes"]):
        raise ValueError
    supported, details = {}, {}
    for attribute in rca["relation_attributes"]:
        if not isinstance(attribute, dict):
            raise ValueError
        identifier, kind = attribute.get("id"), attribute.get("type")
        pairs = attribute.get("supporting_pairs")
        if (not isinstance(identifier, str) or not isinstance(kind, str)
                or not isinstance(pairs, list)):
            raise ValueError
        details[identifier] = {
            "id": identifier, "initial_concept_id": attribute.get("initial_concept_id"),
            "type": kind,
        }
        for pair in pairs:
            if (not isinstance(pair, list) or len(pair) != 2
                    or any(not isinstance(person, str) for person in pair)):
                raise ValueError
            supported.setdefault((tuple(sorted(pair)), kind), set()).add(identifier)
    return supported, details
def _find_relationship(stage, pair, kind):
    rows = stage.get("pair_results")
    if not isinstance(rows, list):
        return None
    names = set(pair)
    for row in rows:
        if not isinstance(row, dict):
            continue
        people = row.get("people")
        if not isinstance(people, list) or len(people) != 2 or set(people) != names:
            continue
        relationships = row.get("relationships")
        if not isinstance(relationships, dict):
            return None
        relation = relationships.get(kind)
        if isinstance(relation, dict):
            return relation
    return None
def _interpretation(relation):
    if not isinstance(relation, dict):
        return None
    return {key: relation.get(key) for key in (
        "status", "reason", "coverage_status", "fact_status", "weight")}
def _support_entry(key, groups, details, stage, prefix):
    pair, kind = key
    identifiers = sorted(groups[key])
    relation = _find_relationship(stage, pair, kind)
    return {
        "people": list(pair), "type": kind,
        "relation_attributes": identifiers,
        "attributes": [details[identifier] for identifier in identifiers],
        f"{prefix}_status": relation.get("status") if isinstance(relation, dict) else None,
        f"{prefix}_interpretation": _interpretation(relation),
    }
def _compare_supporting_pairs(previous, current):
    try:
        before, before_details = _supporting_maps(previous.get("rca"))
        after, after_details = _supporting_maps(current.get("rca"))
    except ValueError:
        return _not_comparable("缺少或無效的關係屬性支持配對輸入。", added=[], removed=[],
                               previous_count=None, current_count=None)
    added = sorted(after.keys() - before.keys())
    removed = sorted(before.keys() - after.keys())
    return {
        "status": "changed" if added or removed else "unchanged", "reason": None,
        "previous_count": len(before), "current_count": len(after),
        "added": [_support_entry(key, after, after_details, previous, "previous")
                  for key in added],
        "removed": [_support_entry(key, before, before_details, current, "current")
                    for key in removed],
    }
def _pair_interpretations(stage):
    rows = stage.get("pair_results")
    if not isinstance(rows, list) or not rows:
        raise ValueError
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError
        people, relationships = row.get("people"), row.get("relationships")
        if (not isinstance(people, list) or len(people) != 2
                or any(not isinstance(person, str) for person in people)
                or not isinstance(relationships, dict)):
            raise ValueError
        pair = tuple(sorted(people))
        for kind in RELATION_TYPES:
            relation = relationships.get(kind)
            if not isinstance(relation, dict) or not isinstance(relation.get("status"), str):
                raise ValueError
            result[pair, kind] = relation
    return result
def _compare_pair_interpretations(previous, current):
    try:
        before = _pair_interpretations(previous)
        after = _pair_interpretations(current)
    except ValueError:
        return _not_comparable("缺少或無效的配對判讀輸入。", transitions=[])
    if set(before) != set(after):
        return _not_comparable("前後階段的配對判讀輸入不一致。", transitions=[])
    transitions = []
    for key in sorted(before):
        old, new = before[key], after[key]
        if old["status"] == new["status"]:
            continue
        pair, kind = key
        transitions.append({
            "people": list(pair), "type": kind,
            "previous_status": old["status"], "current_status": new["status"],
            "previous_reason": old.get("reason"), "current_reason": new.get("reason"),
            "previous_coverage_status": old.get("coverage_status"),
            "current_coverage_status": new.get("coverage_status"),
            "previous_fact_status": old.get("fact_status"),
            "current_fact_status": new.get("fact_status"),
        })
    return {"status": "changed" if transitions else "unchanged", "reason": None,
            "transitions": transitions}
def compare_stage_products(previous, current):
    return {
        "from_stage": previous.get("stage"), "to_stage": current.get("stage"),
        "recomputed_concepts": _compare_concepts(previous.get("rca"), current.get("rca")),
        "candidate_members": _compare_candidates(previous.get("rca"), current.get("rca")),
        "supporting_pairs": _compare_supporting_pairs(previous, current),
        "pair_interpretations": _compare_pair_interpretations(previous, current),
    }
def stage_change_records(stages):
    return [compare_stage_products(previous, current)
            for previous, current in zip(stages, stages[1:])]
