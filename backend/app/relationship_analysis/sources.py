"""Select valid RDF inputs and retain the facts supporting each analysis relation."""
from collections import defaultdict
from functools import cache

from rdflib import Graph, RDF, URIRef

from ..generation.vocabulary import AIISO, ENROLLED_IN, FOAF, STUDENT
from ..ontology.relationship_rules_v1 import RULE_VERSION, _generation_status
from ..ontology.rule_history import project
from .catalog import ASSERTED_TYPES, PREDICATE_LABELS, SHARED_TYPES


def typed_uris(graph, kind):
    return {entity for entity in graph.subjects(RDF.type, kind) if isinstance(entity, URIRef)}


def relationship_issue(triple, code, message, affects=None):
    return {"code": code, "message": message,
            "affects": affects,
            **dict(zip(("subject", "predicate", "object"), map(str, triple)))}


def validated_participation(graph, people, issues, overlapping_types=()):
    courses = typed_uris(graph, AIISO.Course).difference(overlapping_types)
    groups = typed_uris(graph, FOAF.Group).difference(overlapping_types)
    students = people.intersection(graph.subjects(RDF.type, STUDENT))
    shared = Graph()
    for entities, kind in ((people, FOAF.Person), (courses, AIISO.Course), (groups, FOAF.Group)):
        for entity in entities:
            shared.add((entity, RDF.type, kind))
    for predicate, subjects, objects, kind in ((ENROLLED_IN, students, courses, "R1"),
                                                (FOAF.member, groups, people, "R2")):
        for subject, object_ in graph.subject_objects(predicate):
            triple = subject, predicate, object_
            if subject in subjects and object_ in objects:
                shared.add(triple)
            else:
                issues.append(relationship_issue(triple, "invalid_endpoint",
                                                 "排除端點或身分不符的修課或成員事實。", [kind]))
    return shared


def _fact(subject, predicate, object_, identity):
    return {"subject": identity(subject), "predicate": str(predicate), "object": identity(object_)}


def _shared_evidence(kind, pair, evidence, identity):
    entity = URIRef(evidence["id"])
    first, second = map(URIRef, pair)
    if kind == "R1":
        facts = [_fact(person, ENROLLED_IN, entity, identity) for person in (first, second)]
    else:
        facts = [_fact(entity, FOAF.member, person, identity) for person in (first, second)]
    return {"kind": "shared_entity", "label": identity(entity)["label"], "entity": identity(entity),
            "facts": facts}


def collect_sources(graph, metadata, rule_version=RULE_VERSION):
    people = typed_uris(graph, FOAF.Person)
    projection = project(graph, metadata, rule_version)
    projected_pairs = set()
    for relationship in projection["relationships"]:
        kind = SHARED_TYPES.get(relationship["type"]["id"])
        if kind is None:
            kind = next((candidate for predicate, candidate in ASSERTED_TYPES.items()
                         if str(predicate) == relationship["type"]["id"]), None)
        if kind:
            projected_pairs.add((kind, tuple(sorted(person["id"] for person in relationship["people"]))))

    @cache
    def identity(entity):
        return {"id": str(entity), "label": str(graph.value(entity, FOAF.name) or entity)}

    issues = []
    shared = project(validated_participation(graph, people, issues), _generation_metadata(metadata), RULE_VERSION)
    evidence_by_pair = defaultdict(list)
    for relation in shared["relationships"]:
        kind = SHARED_TYPES[relation["type"]["id"]]
        pair = tuple(sorted(person["id"] for person in relation["people"]))
        evidence_by_pair[kind, pair].extend(
            _shared_evidence(kind, pair, item, identity) for item in relation["evidence"]
        )

    for predicate, kind in {**ASSERTED_TYPES, **{URIRef(uri): kind for uri, kind in SHARED_TYPES.items()}}.items():
        for subject, object_ in graph.subject_objects(predicate):
            triple = subject, predicate, object_
            if subject not in people or object_ not in people:
                issues.append(relationship_issue(triple, "invalid_endpoint", "排除端點不是有效人物的事實。", [kind]))
            elif subject == object_:
                issues.append(relationship_issue(triple, "self_relation", "排除人物與自身的關係。", [kind]))
            else:
                pair = tuple(sorted(map(str, (subject, object_))))
                if predicate in ASSERTED_TYPES:
                    evidence_by_pair[kind, pair].append({
                        "kind": "asserted_fact", "label": PREDICATE_LABELS[predicate],
                        "facts": [_fact(*triple, identity)],
                    })
                elif (kind, pair) not in evidence_by_pair:
                    issues.append(relationship_issue(triple, "missing_evidence", "排除缺少原始證據的共同關係。", [kind]))

    _unknown_relationship_issues(graph, people, issues)

    evidence_by_pair = {key: evidence for key, evidence in evidence_by_pair.items()
                        if key in projected_pairs}

    identities = {str(person): identity(person) for person in sorted(people, key=str)}
    issues.sort(key=lambda item: (item["predicate"], item["subject"], item["object"]))
    return identities, evidence_by_pair, shared["generation_status"], issues


def _unknown_relationship_issues(graph, people, issues):
    known = set(ASSERTED_TYPES) | {URIRef(uri) for uri in SHARED_TYPES}
    for subject, predicate, object_ in graph:
        if (predicate not in known and isinstance(subject, URIRef) and subject in people
                and isinstance(object_, URIRef) and object_ in people):
            issues.append(relationship_issue((subject, predicate, object_), "unknown_relationship_scope",
                                             "存在模型無法分類的人物關係事實。"))


def relationship_coverage(generation):
    coverage = {"R1": "complete", "R2": "complete"}
    for kind, field in (("R3", "friends"), ("R4", "blood")):
        status = generation[field]
        coverage[kind] = ("complete" if status == "generated" else
                          "not_generated" if status == "not_generated" else "unknown")
    return coverage


def _generation_metadata(metadata):
    return {key: metadata[key] for key, kind in (("generator_version", str), ("generation_status", dict))
            if isinstance(metadata.get(key), kind)}


def recorded_coverage(metadata):
    return relationship_coverage(_generation_status(_generation_metadata(metadata)))
