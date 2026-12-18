"""原兩類別收斂案例的人物、課程固定輸入與稀疏交接。"""
import hashlib
import json

from rdflib import Graph, Literal, RDF, URIRef

from app.generation.vocabulary import AIISO, ENROLLED_IN, EX, FOAF
from app.relationship_analysis.multi_context.definitions import CROSS_RELATIONS

BASE = "https://example.org/rca-two/"
PEOPLE_NAMES = ("p1", "p2", "p3")
COURSE_NAMES = ("c1", "c2", "c3")
STUDENT_NAMES = ("p1", "p2")
FIELD_COURSE = "c2"
ENROLLMENT_PAIRS = (
    ("p1", "c1"), ("p2", "c2"), ("p2", "c3"), ("p3", "c3"),
)
SELECTION_TWO_CATEGORY = {
    "enrollment": ["forward", "reverse"],
    "teaching": [],
    "membership": [],
    "person_relations": [],
}


def person(name):
    return URIRef(f"{BASE}person/{name}")


def course(name):
    return URIRef(f"{BASE}course/{name}")


def build_two_category_graph():
    graph = Graph()
    for name in PEOPLE_NAMES:
        uri = person(name)
        graph.add((uri, RDF.type, FOAF.Person))
        graph.add((uri, FOAF.name, Literal(name)))
    for name in STUDENT_NAMES:
        graph.add((person(name), RDF.type, EX.Student))
    for name in COURSE_NAMES:
        uri = course(name)
        graph.add((uri, RDF.type, AIISO.Course))
        graph.add((uri, FOAF.name, Literal(name)))
    graph.add((course(FIELD_COURSE), EX.field, EX["value/人工智慧"]))
    for person_name, course_name in ENROLLMENT_PAIRS:
        graph.add((person(person_name), ENROLLED_IN, course(course_name)))
    return graph


def write_two_category_inputs(inputs_dir, identifier="twoCategoryRca"):
    inputs_dir.mkdir(parents=True, exist_ok=True)
    turtle = inputs_dir / f"{identifier}.ttl"
    metadata = inputs_dir / f"{identifier}.json"
    turtle.write_text(
        build_two_category_graph().serialize(format="turtle").rstrip() + "\n",
        encoding="utf-8", newline="\n")
    metadata.write_text(json.dumps({
        "id": identifier, "generator_version": "1.6.0",
        "generation_status": {"friends": "not_generated", "blood": "not_generated"},
        "synthetic_case": {
            "people": list(PEOPLE_NAMES), "courses": list(COURSE_NAMES),
            "enrollment": [list(pair) for pair in ENROLLMENT_PAIRS],
        },
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return turtle, metadata


def _version(relation, pairs):
    encoded = json.dumps(
        {"relation": relation, "pairs": sorted([list(pair) for pair in pairs])},
        ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return "pairs-v1-" + hashlib.sha256(encoded).hexdigest()[:16]


def build_two_category_handoff(objects):
    pairs = [[str(person(a)), str(course(b))] for a, b in ENROLLMENT_PAIRS]
    source_category, target_category = CROSS_RELATIONS["enrollment"]["forward"]
    version = _version("enrollment", pairs)
    record = {
        "version": version,
        "source_category": source_category, "target_category": target_category,
        "source_scope": list(objects[source_category]),
        "target_scope": list(objects[target_category]),
        "coverage": "complete", "absence_interpretation": 0, "issues": [],
        "pairs": sorted(pairs),
    }
    return {
        "dataset_id": "twoCategoryRca",
        "relations": {"enrollment": {"version": version, "forward": record}},
    }
