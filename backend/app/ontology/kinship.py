"""Project specific biological kinship facts with their blood entailments."""
from ..generation.vocabulary import (BIOLOGICAL_PARENT_OF, BIOLOGICAL_SIBLING_OF,
                                     BLOOD_RELATED_TO, EX, FOAF)
from .blood import blood_relationships

SIBLING_LABEL = "親兄弟姊妹"


def _identity(graph, person):
    return {"id": str(person), "label": str(graph.value(person, FOAF.name) or person)}


def _fact(graph, subject, predicate, object_):
    return {"subject": _identity(graph, subject), "predicate": str(predicate),
            "object": _identity(graph, object_)}


def _inferred_blood(graph, first, second):
    return [{"subject": _identity(graph, subject), "object": _identity(graph, object_)}
            for subject, object_ in ((first, second), (second, first))]


def _specific_relation(graph, subject, object_, predicate, label, direction, facts):
    return {
        "people": [_identity(graph, subject), _identity(graph, object_)],
        "type": {"id": str(predicate), "label": label},
        "category": {"id": str(BLOOD_RELATED_TO), "label": "血緣"},
        "supercategory": {"id": str(EX.biologicalKinshipWith),
                          "label": "生物學親屬關係"},
        "direction": direction,
        "asserted_facts": facts,
        "inferred_blood": _inferred_blood(graph, subject, object_),
        "evidence": [],
    }


def kinship_relationships(graph, people):
    people = set(people)
    siblings = {}
    sibling_facts = sorted(graph.subject_objects(BIOLOGICAL_SIBLING_OF),
                           key=lambda fact: (str(fact[0]), str(fact[1])))
    for first, second in sibling_facts:
        if first in people and second in people and first != second:
            pair = tuple(sorted((first, second), key=str))
            siblings.setdefault(pair, []).append(_fact(graph, first, BIOLOGICAL_SIBLING_OF, second))

    parents = [(parent, child) for parent, child in graph.subject_objects(BIOLOGICAL_PARENT_OF)
               if parent in people and child in people and parent != child]
    specific_pairs = set(siblings)
    specific_pairs.update(tuple(sorted(pair, key=str)) for pair in parents)

    relationships = []
    for pair, facts in sorted(siblings.items(), key=lambda item: tuple(map(str, item[0]))):
        first, second = pair
        relationships.append(_specific_relation(
            graph, first, second, BIOLOGICAL_SIBLING_OF, SIBLING_LABEL, "symmetric", facts))
    for parent, child in sorted(parents, key=lambda pair: tuple(map(str, pair))):
        relationships.append(_specific_relation(
            graph, parent, child, BIOLOGICAL_PARENT_OF, "生物學父母", "directed",
            [_fact(graph, parent, BIOLOGICAL_PARENT_OF, child)]))

    represented_pairs = {tuple(str(person) for person in pair) for pair in specific_pairs}
    relationships.extend(relation for relation in blood_relationships(graph, people)
                         if tuple(person["id"] for person in relation["people"])
                         not in represented_pairs)
    return relationships
