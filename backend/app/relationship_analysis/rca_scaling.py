"""Scale person concepts with one round of relation attributes."""

from ..formal_contexts.tables import BinaryTable
from ..lattices.service import build

SCALING_RULE = "one_round_existential"


def scale_rca(table, initial_concepts, handoff, minimum_size):
    relation_attributes = _relation_attributes(initial_concepts, handoff)
    scaled_concepts = build(_augment(table, relation_attributes))["concepts"]
    diagnostics = _diagnostics(table, scaled_concepts, relation_attributes, minimum_size)
    return {
        "scaling_rule": SCALING_RULE,
        "used_types": handoff["used_types"],
        "insufficient_types": handoff["insufficient_types"],
        "binary_relations": handoff["binary_relations"],
        "relation_attributes": relation_attributes,
        "scaled_concepts": scaled_concepts,
        "candidates": [item for item in diagnostics if item["eligible"]],
        "excluded_concepts": [item for item in diagnostics if not item["eligible"]],
    }


def _relation_attributes(concepts, handoff):
    pairs = handoff["binary_relations"]["pairs"]
    result = []
    for concept in concepts:
        extent = set(concept["objects"])
        for kind in handoff["used_types"]:
            directed = [direction for pair in pairs[kind]
                        for direction in (pair, pair[::-1])]
            supporting = sorted({tuple(pair) for pair in directed if pair[1] in extent})
            by_person = {}
            for person, member in supporting:
                by_person.setdefault(person, []).append([person, member])
            result.append({
                "id": f"rca:{concept['id']}:{kind}",
                "initial_concept_id": concept["id"],
                "type": kind,
                "scaling_rule": SCALING_RULE,
                "objects": sorted(by_person),
                "supporting_pairs": [list(pair) for pair in supporting],
                "supporting_pairs_by_person": {
                    person: by_person[person] for person in sorted(by_person)},
            })
    return result


def _augment(table, relation_attributes):
    people = [item["uri"] for item in table.row_entities]
    values = [list(row) for row in table.values]
    for row, person in zip(values, people):
        row.extend(int(person in attribute["objects"]) for attribute in relation_attributes)
    columns = table.columns + [item["id"] for item in relation_attributes]
    return BinaryTable(table.rows, columns, values, table.row_entities, table.column_entities)


def _diagnostics(table, concepts, relation_attributes, minimum_size):
    by_id = {item["id"]: item for item in relation_attributes}
    original_columns = {name for name in table.columns}
    population = sorted(item["uri"] for item in table.row_entities)
    population_size = len(population)
    result = []
    for concept in concepts:
        attributes = list(concept["attributes"])
        sources = [by_id[item] for item in attributes if item in by_id]
        extent = sorted(concept["objects"])
        eligible = (bool(sources) and len(extent) >= minimum_size
                    and len(extent) < population_size)
        reasons = _exclusion_reasons(
            eligible, bool(sources), len(extent), population_size, minimum_size)
        supporting = sorted({
            tuple(pair) for item in sources for pair in item["supporting_pairs"]
            if pair[0] in extent})
        entry = {
            "concept_id": concept["id"],
            "extent": extent,
            "intent": attributes,
            "people": extent,
            "relation_attributes": [item["id"] for item in sources],
            "initial_concepts": sorted({item["initial_concept_id"] for item in sources}),
            "supporting_pairs": [list(pair) for pair in supporting],
            "eligible": eligible,
            "exclusion_reason": reasons[0] if reasons else None,
            "exclusion_reasons": reasons,
        }
        if eligible:
            original = [attr for attr in attributes if attr in original_columns]
            original_people = _matching_people(table, original, population)
            entry.update({
                "original_attribute_people": original_people,
                "full_intent_people": extent,
                "relation_attributes_narrowed": set(extent) < set(original_people),
            })
        result.append(entry)
    return result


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


def _matching_people(table, original_attributes, population):
    if not original_attributes:
        return list(population)
    indexes = [table.columns.index(attribute) for attribute in original_attributes]
    return sorted(
        entity["uri"] for entity, row in zip(table.row_entities, table.values)
        if all(row[index] for index in indexes)
    )
