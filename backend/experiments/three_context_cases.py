"""三類別 RCA 規格案例的固定 RDF 輸入與等價配對交接。"""
import hashlib
import json
from rdflib import Graph, Literal, RDF, URIRef

from app.generation.vocabulary import (
    AIISO, COMMUNITY, ENROLLED_IN, EX, FOAF,
)
from app.relationship_analysis.multi_context.definitions import CROSS_RELATIONS

BASE = "https://example.org/rca-three/"
PEOPLE_NAMES = ("P", "Q", "R", "S", "T")
COURSE_NAMES = ("A", "B", "C")
COMMUNITY_NAMES = ("X", "Y", "Z")
ENROLLMENT_PAIRS = (("P", "A"), ("Q", "B"), ("R", "B"), ("S", "C"), ("T", "C"))
MEMBERSHIP_PAIRS = (("P", "X"), ("Q", "X"), ("R", "Y"), ("S", "Z"), ("T", "Z"))
SELECTION_FULL = {
    "enrollment": ["forward", "reverse"],
    "teaching": [],
    "membership": ["forward", "reverse"],
    "person_relations": [],
}
SELECTION_NO_MEMBERSHIP = {
    "enrollment": ["forward", "reverse"],
    "teaching": [],
    "membership": [],
    "person_relations": [],
}


def person(name):
    return URIRef(f"{BASE}person/{name}")


def course(name):
    return URIRef(f"{BASE}course/{name}")


def community(name):
    return URIRef(f"{BASE}community/{name}")


def build_graph():
    graph = Graph()
    for name in PEOPLE_NAMES:
        uri = person(name)
        graph.add((uri, RDF.type, FOAF.Person))
        graph.add((uri, FOAF.name, Literal(name)))
    graph.add((person("S"), RDF.type, EX.Student))
    shared_field = EX["value/人工智慧"]
    for name in COURSE_NAMES:
        uri = course(name)
        graph.add((uri, RDF.type, AIISO.Course))
        graph.add((uri, FOAF.name, Literal(name)))
        graph.add((uri, EX.field, shared_field))
    for name in COMMUNITY_NAMES:
        uri = community(name)
        graph.add((uri, RDF.type, COMMUNITY))
        graph.add((uri, FOAF.name, Literal(name)))
    graph.add((community("X"), EX.communityType, EX["研究團隊"]))
    for person_name, course_name in ENROLLMENT_PAIRS:
        graph.add((person(person_name), ENROLLED_IN, course(course_name)))
    for person_name, community_name in MEMBERSHIP_PAIRS:
        graph.add((community(community_name), FOAF.member, person(person_name)))
    return graph


def write_inputs(inputs_dir, identifier="threeContextRca"):
    inputs_dir.mkdir(parents=True, exist_ok=True)
    turtle = inputs_dir / f"{identifier}.ttl"
    metadata = inputs_dir / f"{identifier}.json"
    turtle.write_text(
        build_graph().serialize(format="turtle").rstrip() + "\n",
        encoding="utf-8", newline="\n")
    metadata.write_text(json.dumps({
        "id": identifier, "generator_version": "1.6.0",
        "generation_status": {"friends": "not_generated", "blood": "not_generated"},
        "synthetic_case": {
            "people": list(PEOPLE_NAMES), "courses": list(COURSE_NAMES),
            "communities": list(COMMUNITY_NAMES),
            "enrollment": [list(pair) for pair in ENROLLMENT_PAIRS],
            "membership": [list(pair) for pair in MEMBERSHIP_PAIRS],
        },
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return turtle, metadata


def _version(relation, pairs):
    encoded = json.dumps(
        {"relation": relation, "pairs": sorted([list(pair) for pair in pairs])},
        ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return "pairs-v1-" + hashlib.sha256(encoded).hexdigest()[:16]


def _forward_record(relation, objects, established, mode):
    source_category, target_category = CROSS_RELATIONS[relation]["forward"]
    source_scope = list(objects[source_category])
    target_scope = list(objects[target_category])
    pair_set = {tuple(pair) for pair in established}
    record = {
        "version": _version(relation, established),
        "source_category": source_category, "target_category": target_category,
        "source_scope": source_scope, "target_scope": target_scope,
        "coverage": "complete", "absence_interpretation": 0, "issues": [],
    }
    if mode == "sparse":
        record["pairs"] = sorted([list(pair) for pair in pair_set])
    elif mode == "dense":
        record["entries"] = [
            [source, target, int((source, target) in pair_set)]
            for source in source_scope for target in target_scope
        ]
    else:
        raise ValueError(f"未知的交接形式：{mode}")
    return record


def build_handoff(objects, mode="sparse"):
    enrollment = [[str(person(a)), str(course(b))] for a, b in ENROLLMENT_PAIRS]
    membership = [[str(person(a)), str(community(b))] for a, b in MEMBERSHIP_PAIRS]
    record_mode = "dense" if mode == "dense" else "sparse"
    relations = {
        "enrollment": {
            "version": _version("enrollment", enrollment),
            "forward": _forward_record("enrollment", objects, enrollment, record_mode),
        },
        "teaching": {
            "version": _version("teaching", []),
            "forward": _forward_record("teaching", objects, [], record_mode),
        },
        "membership": {
            "version": _version("membership", membership),
            "forward": _forward_record("membership", objects, membership, record_mode),
        },
    }
    if mode == "incomplete":
        partial_version = _version("membership-reverse-partial",
                                   [[str(community("X")), str(person("P"))]])
        relations["membership"]["reverse"] = {
            "version": partial_version,
            "source_category": "communities", "target_category": "people",
            "source_scope": list(objects["communities"]),
            "target_scope": list(objects["people"]),
            "coverage": "unknown", "absence_interpretation": "unknown",
            "issues": [],
            "pairs": [[str(community("X")), str(person("P"))]],
        }
    return {
        "dataset_id": "threeContextRca",
        "relations": relations,
    }
