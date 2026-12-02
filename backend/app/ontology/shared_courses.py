"""Frozen shared-course-v1 projection retained for historical recalculation."""
from collections import defaultdict
from itertools import combinations

from rdflib import Graph, RDF

from ..generation.vocabulary import AIISO, ENROLLED_IN, EX, FOAF, STUDENT, TEACHER

RULE_VERSION = "shared-course-v1"


def _identity(graph, uri):
    return {"id": str(uri), "label": str(graph.value(uri, FOAF.name) or uri)}


def _generation_status(metadata):
    # Existing generator releases through 1.3.1 did not create these facts.
    version = metadata.get("generator_version", "")
    try:
        parts = tuple(int(part) for part in version.split("."))
    except (TypeError, ValueError):
        parts = ()
    status = "not_generated" if len(parts) == 3 and (1, 0, 0) <= parts <= (1, 3, 1) else "unknown"
    recorded = metadata.get("generation_status") or {}
    return {kind: recorded.get(kind, status) for kind in ("friends", "blood")}


def shared_courses(graph: Graph, metadata: dict) -> dict:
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
    relationships = []
    for pair, shared in sorted(evidence.items(), key=lambda item: tuple(map(str, item[0]))):
        relationships.append({
            "people": [_identity(graph, person) for person in pair],
            "type": {"id": str(EX.sharedCourseWith), "label": "共同修課"},
            "category": {"id": str(EX.sharedParticipationWith), "label": "共同參與關係"},
            "evidence": [_identity(graph, course) for course in sorted(shared, key=str)],
        })
    return {"rule_version": RULE_VERSION,
            "historical_version": metadata.get("person_relationship_rule_version")
                                  or metadata.get("rule_version") or "unknown",
            "generation_status": _generation_status(metadata),
            "relationships": relationships}
