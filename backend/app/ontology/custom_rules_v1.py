"""Frozen rules for shared courses and shared communities."""
from collections import defaultdict
from itertools import combinations

from rdflib import Graph, Namespace, RDF

FOAF = Namespace("http://xmlns.com/foaf/0.1/")
AIISO = Namespace("http://purl.org/vocab/aiiso/schema#")
EX = Namespace("https://example.org/national-science/")
RULE_VERSION = "shared-participation-v1"


def _identity(graph, resource):
    return {"id": str(resource), "label": str(graph.value(resource, FOAF.name) or resource)}


def _participation(graph, evidence_by_resource, rule, predicate):
    pairs = defaultdict(list)
    for resource, people in evidence_by_resource.items():
        for pair in combinations(sorted(people, key=str), 2):
            pairs[pair].append(resource)
    triples, relationships = set(), []
    for pair, evidence in sorted(pairs.items(), key=lambda row: tuple(map(str, row[0]))):
        first, second = pair
        triples.update(((first, predicate, second), (second, predicate, first)))
        relationships.append({
            "rule": rule, "property": str(predicate),
            "people": [_identity(graph, person) for person in pair],
            "evidence": [_identity(graph, item) for item in sorted(evidence, key=str)],
        })
    return triples, relationships


def derive(graph: Graph):
    """Return symmetric RDF additions and aggregated evidence from a closed graph."""
    return _derive(graph, set)


def _derive(graph, resources):
    people = resources(graph.subjects(RDF.type, FOAF.Person))
    courses = resources(graph.subjects(RDF.type, AIISO.Course))
    enrollments = defaultdict(set)
    for person, course in graph.subject_objects(EX.enrolledIn):
        if person in people and course in courses:
            enrollments[course].add(person)
    course_triples, course_rows = _participation(
        graph, enrollments, "R1", EX.sharedCourseWith)

    groups = resources(graph.subjects(RDF.type, FOAF.Group))
    members = defaultdict(set)
    for group, person in graph.subject_objects(FOAF.member):
        if group in groups and person in people:
            members[group].add(person)
    group_triples, group_rows = _participation(
        graph, members, "R2", EX.sharedCommunityWith)
    return course_triples | group_triples, course_rows + group_rows
