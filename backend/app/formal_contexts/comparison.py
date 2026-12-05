"""Build same-axis binary contexts across the stages of one inference job."""
from rdflib import Graph, Literal
from rdflib.namespace import RDF

from ..generation.vocabulary import (ACTIVITY, AIISO, BIOLOGICAL_PARENT_OF,
    BIOLOGICAL_SIBLING_OF, BLOOD_RELATED_TO, COMMUNITY, COMMUNITY_TYPE, DIFFICULTY,
    ENROLLED_IN, EX, EXPERTISE, FIELD, FOAF, INTEREST, TEACHES_COURSE,
    TEACHING_METHOD, THEME)
from ..ontology.relationship_rules_v1 import FRIEND_OF
from .tables import _context, _label, _relation

RELATION_TYPES = (
    ("R1", EX.sharedCourseWith), ("R2", EX.sharedCommunityWith),
    ("R3", FRIEND_OF), ("R4", BLOOD_RELATED_TO),
)
R4_EVIDENCE = (EX.biologicalKinshipWith, BLOOD_RELATED_TO,
               BIOLOGICAL_SIBLING_OF, BIOLOGICAL_PARENT_OF)
R4_DIRECTIONAL_EVIDENCE = (BIOLOGICAL_SIBLING_OF, BIOLOGICAL_PARENT_OF)


def _union(graphs):
    combined = Graph()
    for graph in graphs.values():
        for triple in graph:
            combined.add(triple)
    return combined


def _fixed_resources(graphs):
    people, courses, communities = set(), set(), set()
    for graph in graphs.values():
        people.update(graph.subjects(RDF.type, FOAF.Person))
        people.update(graph.subjects(RDF.type, EX.Student))
        people.update(graph.subjects(RDF.type, EX.Teacher))
        people.update(graph.objects(None, FOAF.member))
        people.update(graph.subjects(INTEREST, None))
        people.update(graph.subjects(EXPERTISE, None))
        courses.update(graph.subjects(RDF.type, AIISO.Course))
        for predicate in (FIELD, DIFFICULTY, TEACHING_METHOD):
            courses.update(graph.subjects(predicate, None))
        communities.update(graph.subjects(RDF.type, COMMUNITY))
        communities.update(graph.subjects(FOAF.member, None))
        for predicate in (COMMUNITY_TYPE, THEME, ACTIVITY):
            communities.update(graph.subjects(predicate, None))
        for predicate in (ENROLLED_IN, TEACHES_COURSE):
            people.update(graph.subjects(predicate, None))
            courses.update(graph.objects(None, predicate))
        for _, predicate in RELATION_TYPES:
            people.update(graph.subjects(predicate, None))
            people.update(graph.objects(None, predicate))
        for predicate in R4_EVIDENCE:
            people.update(graph.subjects(predicate, None))
            people.update(graph.objects(None, predicate))
    people = {item for item in people if not isinstance(item, Literal)}
    courses = {item for item in courses if not isinstance(item, Literal)}
    communities = {item for item in communities if not isinstance(item, Literal)}
    return (sorted(people, key=str), sorted(courses, key=str),
            sorted(communities, key=str))


def _pair_keys(graphs):
    pairs = set()
    for graph in graphs.values():
        for relation, relation_predicate in RELATION_TYPES:
            predicates = R4_EVIDENCE if relation == "R4" else (relation_predicate,)
            for predicate in predicates:
                for first, second in graph.subject_objects(predicate):
                    if (first != second and not isinstance(first, Literal)
                            and not isinstance(second, Literal)):
                        pairs.add(tuple(sorted((first, second), key=str)))
    return sorted(pairs, key=lambda row: (str(row[0]), str(row[1])))


def _pair_table(graph, labels, keys):
    pairs, values, evidence = [], [], []
    evidence_by_pair = {}
    for subject, predicate, object_ in graph:
        if predicate in R4_DIRECTIONAL_EVIDENCE and not isinstance(object_, Literal):
            key = frozenset((subject, object_))
            evidence_by_pair.setdefault(key, []).append({
                "subject": {"uri": str(subject), "label": _label(labels, subject)},
                "predicate": str(predicate),
                "object": {"uri": str(object_), "label": _label(labels, object_)},
            })
    for first, second in keys:
        pairs.append((first, second))
        values.append([
            int((first, predicate, second) in graph or
                (second, predicate, first) in graph)
            for _, predicate in RELATION_TYPES
        ])
        evidence.append(sorted(evidence_by_pair.get(frozenset((first, second)), []),
                               key=lambda item: (item["subject"]["uri"], item["predicate"],
                                                 item["object"]["uri"])))
    identities = [{"uri": f"{first}|{second}",
                   "label": f"{_label(labels, first)} ↔ {_label(labels, second)}",
                   "people": [{"uri": str(first), "label": _label(labels, first)},
                              {"uri": str(second), "label": _label(labels, second)}],
                   "kinship_evidence": facts}
                  for (first, second), facts in zip(pairs, evidence)]
    columns = [relation for relation, _ in RELATION_TYPES]
    column_entities = [{"uri": str(predicate), "label": relation}
                       for relation, predicate in RELATION_TYPES]
    return {**_relation_table(identities, columns, values, column_entities),
            "relation_labels": {relation: str(predicate)
                                for relation, predicate in RELATION_TYPES}}


def _relation_table(rows, columns, values, column_entities):
    return {"rows": [row["label"] for row in rows], "columns": columns,
            "values": values, "row_entities": rows,
            "column_entities": column_entities}


def fixed_context_comparison(stages: dict[str, Graph]) -> dict:
    """Project each stage independently while pinning entities and fields to the union."""
    labels = _union(stages)
    people, courses, communities = _fixed_resources(stages)
    pair_keys = _pair_keys(stages)
    result = {}
    for name, graph in stages.items():
        result[name] = {
            "tables": {
                "people": _context(graph, "person", people, labels).to_dict(),
                "courses": _context(graph, "course", courses, labels).to_dict(),
                "communities": _context(graph, "community", communities, labels).to_dict(),
                "enrollment": _relation(graph, people, courses, ENROLLED_IN,
                                        label_graph=labels).to_dict(),
                "teaching": _relation(graph, people, courses, TEACHES_COURSE,
                                      label_graph=labels).to_dict(),
                "membership": _relation(graph, people, communities, FOAF.member,
                                        reverse=True, label_graph=labels).to_dict(),
                "person_pairs": _pair_table(graph, labels, pair_keys),
            }
        }
    return {"stage_order": list(stages), "stages": result}
