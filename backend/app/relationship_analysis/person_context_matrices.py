"""Expand a relationship analysis export into four person-by-person contexts."""
from ..relation_catalog import RELATION_TYPES
from .rca_input import prepare_binary_rca_input


def build_person_context_matrices(export):
    handoff = prepare_binary_rca_input(export, list(RELATION_TYPES))
    binary = handoff["binary_relations"]
    people = sorted(set(binary["people"]))
    identities = _identities(export, people)
    matrices = []
    for kind, (label, _) in RELATION_TYPES.items():
        established = {tuple(sorted(pair)) for pair in binary["pairs"][kind]}
        absent = binary["absence_interpretation"][kind]
        values = []
        for first in people:
            row = []
            for second in people:
                pair = tuple(sorted((first, second)))
                row.append(1 if pair in established else (0 if absent == 0 else "unknown"))
            values.append(row)
        matrices.append({"type": kind, "label": label, "row_people": people,
                         "column_people": people, "values": values,
                         "absence_interpretation": absent})
    profile = export.get("weight_profile")
    return {"format_version": 1, "dataset_id": handoff["dataset_id"],
            "data_version": handoff["data_version"],
            "source_analysis_version": {
                "rule_version": export.get("rule_version"),
                "schema_version": export.get("schema_version"),
                "strategy_version": export.get("strategy_version"),
                "weight_version": profile.get("id") if isinstance(profile, dict) else None,
            }, "people": identities, "matrices": matrices}


def _identities(export, people):
    labels = {person: person for person in people}
    relationships = export.get("relationships", [])
    if isinstance(relationships, list):
        for relationship in relationships:
            for person in relationship.get("people", []) if isinstance(relationship, dict) else []:
                if (isinstance(person, dict) and person.get("id") in labels
                        and isinstance(person.get("label"), str)):
                    labels[person["id"]] = person["label"]
    return [{"uri": person, "label": labels[person]} for person in people]
