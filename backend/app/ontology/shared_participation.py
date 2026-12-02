"""Derive shared participation relationships from current source facts."""
from collections import defaultdict
from itertools import combinations

from rdflib import Graph, RDF

from ..generation.vocabulary import EX, FOAF, STUDENT, TEACHER
from .shared_courses import shared_courses
from .friends import friend_relationships
from .kinship import kinship_relationships

RULE_VERSION = "shared-participation-v1"


def person_relationships(graph: Graph, metadata: dict) -> dict:
    def identity(uri):
        return {"id": str(uri), "label": str(graph.value(uri, FOAF.name) or uri)}

    result = shared_courses(graph, metadata)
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
            "people": [identity(person) for person in pair],
            "type": {"id": str(EX.sharedCommunityWith), "label": "共同社團"},
            "category": {"id": str(EX.sharedParticipationWith), "label": "共同參與關係"},
            "evidence": [identity(community) for community in sorted(shared, key=str)],
        })
    result["rule_version"] = RULE_VERSION
    result["relationships"].extend(friend_relationships(graph, people))
    result["relationships"].extend(kinship_relationships(graph, people))
    return result
