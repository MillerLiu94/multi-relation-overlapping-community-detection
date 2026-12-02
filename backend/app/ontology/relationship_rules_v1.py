"""Frozen shared-participation-v1 executable rule bundle."""
from collections import defaultdict
from itertools import combinations
from rdflib import Graph, Namespace, RDF, URIRef

FOAF = Namespace("http://xmlns.com/foaf/0.1/")
AIISO = Namespace("http://purl.org/vocab/aiiso/schema#")
EX = Namespace("https://example.org/national-science/")
ENROLLED_IN = EX.enrolledIn
STUDENT, TEACHER = EX.Student, EX.Teacher
BLOOD_RELATED_TO = EX.bloodRelatedTo
BIOLOGICAL_SIBLING_OF, BIOLOGICAL_PARENT_OF = EX.biologicalSiblingOf, EX.biologicalParentOf

RULE_VERSION = "shared-participation-v1"
COURSE_RULE_VERSION = "shared-course-v1"
FRIEND_OF = URIRef("http://purl.org/vocab/relationship/friendOf")


def _identity(graph, person):
    return {"id": str(person), "label": str(graph.value(person, FOAF.name) or person)}


def _generation_status(metadata):
    version = metadata.get("generator_version", "")
    try:
        parts = tuple(int(part) for part in version.split("."))
    except (TypeError, ValueError):
        parts = ()
    default = "not_generated" if len(parts) == 3 and (1, 0, 0) <= parts <= (1, 3, 1) else "unknown"
    recorded = metadata.get("generation_status") or {}
    return {kind: recorded.get(kind, default) for kind in ("friends", "blood")}


def shared_courses_v1(graph: Graph, metadata: dict) -> dict:
    people = set()
    for kind in (FOAF.Person, STUDENT, TEACHER):
        people.update(graph.subjects(RDF.type, kind))
    courses = set(graph.subjects(RDF.type, AIISO.Course))
    enrollments = defaultdict(set)
    for person, course in graph.subject_objects(ENROLLED_IN):
        if person in people and course in courses:
            enrollments[course].add(person)
    evidence = defaultdict(list)
    for course, enrolled in enrollments.items():
        for pair in combinations(sorted(enrolled, key=str), 2):
            evidence[pair].append(course)
    relationships = [{
        "people": [_identity(graph, person) for person in pair],
        "type": {"id": str(EX.sharedCourseWith), "label": "共同修課"},
        "category": {"id": str(EX.sharedParticipationWith), "label": "共同參與關係"},
        "evidence": [_identity(graph, item) for item in sorted(shared, key=str)],
    } for pair, shared in sorted(evidence.items(), key=lambda item: tuple(map(str, item[0])))]
    return {"rule_version": COURSE_RULE_VERSION,
            "historical_version": metadata.get("person_relationship_rule_version")
                                 or metadata.get("rule_version") or "unknown",
            "generation_status": _generation_status(metadata), "relationships": relationships}


def _undirected(graph, people, predicate, label, category, category_label):
    pairs = {tuple(sorted((first, second), key=str))
             for first, second in graph.subject_objects(predicate)
             if first in people and second in people and first != second}
    return [{
        "people": [_identity(graph, person) for person in pair],
        "type": {"id": str(predicate), "label": label},
        "category": {"id": str(category), "label": category_label},
        "evidence": [],
    } for pair in sorted(pairs, key=lambda pair: tuple(map(str, pair)))]


def _fact(graph, subject, predicate, object_):
    return {"subject": _identity(graph, subject), "predicate": str(predicate),
            "object": _identity(graph, object_)}


def _specific(graph, subject, object_, predicate, label, direction, facts):
    first, second = _identity(graph, subject), _identity(graph, object_)
    return {
        "people": [first, second],
        "type": {"id": str(predicate), "label": label},
        "category": {"id": str(BLOOD_RELATED_TO), "label": "血緣"},
        "supercategory": {"id": str(EX.biologicalKinshipWith), "label": "生物學親屬關係"},
        "direction": direction, "asserted_facts": facts,
        "inferred_blood": [{"subject": first, "object": second},
                            {"subject": second, "object": first}],
        "evidence": [],
    }


def _kinship(graph, people):
    siblings, parents = {}, []
    for first, second in sorted(graph.subject_objects(BIOLOGICAL_SIBLING_OF),
                                key=lambda fact: (str(fact[0]), str(fact[1]))):
        if first in people and second in people and first != second:
            pair = tuple(sorted((first, second), key=str))
            siblings.setdefault(pair, []).append(_fact(graph, first, BIOLOGICAL_SIBLING_OF, second))
    parents = [(parent, child) for parent, child in graph.subject_objects(BIOLOGICAL_PARENT_OF)
               if parent in people and child in people and parent != child]
    specific = set(siblings)
    specific.update(tuple(sorted(pair, key=str)) for pair in parents)
    relations = []
    for pair, facts in sorted(siblings.items(), key=lambda item: tuple(map(str, item[0]))):
        relations.append(_specific(graph, pair[0], pair[1], BIOLOGICAL_SIBLING_OF,
                                   "生物學手足", "symmetric", facts))
    for parent, child in sorted(parents, key=lambda pair: tuple(map(str, pair))):
        relations.append(_specific(graph, parent, child, BIOLOGICAL_PARENT_OF,
                                   "生物學父母", "directed",
                                   [_fact(graph, parent, BIOLOGICAL_PARENT_OF, child)]))
    represented = {tuple(str(person) for person in pair) for pair in specific}
    blood = _undirected(graph, people, BLOOD_RELATED_TO, "血緣",
                        EX.biologicalKinshipWith, "生物學親屬關係")
    return relations + [relation for relation in blood
                        if tuple(person["id"] for person in relation["people"]) not in represented]


def person_relationships(graph: Graph, metadata: dict) -> dict:
    result = shared_courses_v1(graph, metadata)
    people = set()
    for kind in (FOAF.Person, STUDENT, TEACHER):
        people.update(graph.subjects(RDF.type, kind))
    communities = set(graph.subjects(RDF.type, FOAF.Group))
    members = defaultdict(set)
    for community, person in graph.subject_objects(FOAF.member):
        if community in communities and person in people:
            members[community].add(person)
    evidence = defaultdict(list)
    for community, participants in members.items():
        for pair in combinations(sorted(participants, key=str), 2):
            evidence[pair].append(community)
    for pair, shared in sorted(evidence.items(), key=lambda item: tuple(map(str, item[0]))):
        result["relationships"].append({
            "people": [_identity(graph, person) for person in pair],
            "type": {"id": str(EX.sharedCommunityWith), "label": "共同社團"},
            "category": {"id": str(EX.sharedParticipationWith), "label": "共同參與關係"},
            "evidence": [_identity(graph, item) for item in sorted(shared, key=str)],
        })
    result["rule_version"] = RULE_VERSION
    friend = _undirected(graph, people, FRIEND_OF, "好友", FOAF.knows, "相識（foaf:knows）")
    result["relationships"].extend(friend)
    result["relationships"].extend(_kinship(graph, people))
    return result
