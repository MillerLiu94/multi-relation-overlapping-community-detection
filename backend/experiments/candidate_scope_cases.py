"""E5 候選範圍對照使用的固定五人與六人 RDF 輸入。"""
import json

from rdflib import Graph, Literal, RDF, URIRef

from app.formal_contexts.tables import attribute_values
from app.generation.vocabulary import AIISO, EX, FOAF

FIVE_BASE = "https://example.org/rca-five/"
SIX_BASE = "https://example.org/rca-six/"
FRIEND_OF = URIRef("http://purl.org/vocab/relationship/friendOf")

CASE_SPECS = (
    {
        "key": "fivePerson",
        "identifier": "candidateScopeFive",
        "expected_candidates": ((("P", "Q", "R"), False),
                                (("P", "Q", "R", "S"), True)),
        "expected_study_excluded": (("P", "Q", "R"),),
        "expected_baseline_communities": None,
        "expected_study_communities": None,
        "expected_baseline_overlap": None,
        "expected_study_overlap": None,
        "expect_same_output": True,
    },
    {
        "key": "sixPerson",
        "identifier": "candidateScopeSix",
        "expected_candidates": ((("A", "B", "C"), False),
                                (("C", "D", "E", "F"), True)),
        "expected_study_excluded": (("A", "B", "C"),),
        "expected_baseline_communities": (("A", "B", "C"), ("C", "D", "E", "F")),
        "expected_study_communities": (("C", "D", "E", "F"),),
        "expected_baseline_overlap": ("C",),
        "expected_study_overlap": (),
        "expect_same_output": False,
    },
)


def _person_graph(base, names):
    graph = Graph()
    person = {name: URIRef(base + name) for name in names}
    for name, uri in person.items():
        graph.add((uri, RDF.type, FOAF.Person))
        graph.add((uri, FOAF.name, Literal(name)))
    graph.add((URIRef(base + "course"), RDF.type, AIISO.Course))
    graph.add((URIRef(base + "club"), RDF.type, FOAF.Group))
    return graph, person


def five_graph():
    graph, person = _person_graph(FIVE_BASE, "PQRST")
    interest = attribute_values("interests")[0]
    for name in "PQR":
        graph.add((person[name], FOAF.topic_interest, interest))
    for first, second in ("PQ", "QR", "RS"):
        graph.add((person[first], FRIEND_OF, person[second]))
    graph.add((person["P"], EX.bloodRelatedTo, person["T"]))
    return graph


def six_graph():
    graph, person = _person_graph(SIX_BASE, "ABCDEF")
    interest = attribute_values("interests")[0]
    for name in "ABC":
        graph.add((person[name], FOAF.topic_interest, interest))
    for first, second in ("AB", "AC", "BC"):
        graph.add((person[first], FRIEND_OF, person[second]))
    for first, second in ("CD", "CE", "CF", "DE", "DF", "EF"):
        graph.add((person[first], EX.bloodRelatedTo, person[second]))
    return graph


def build_graph(key):
    if key == "fivePerson":
        return five_graph()
    if key == "sixPerson":
        return six_graph()
    raise ValueError(f"未知案例：{key}")


def write_inputs(inputs_dir, identifier, key):
    inputs_dir.mkdir(parents=True, exist_ok=True)
    turtle = inputs_dir / f"{identifier}.ttl"
    metadata = inputs_dir / f"{identifier}.json"
    turtle.write_text(build_graph(key).serialize(format="turtle").rstrip() + "\n",
                      encoding="utf-8", newline="\n")
    metadata.write_text(json.dumps({
        "id": identifier,
        "generator_version": "1.6.0",
        "generation_status": {"friends": "generated", "blood": "generated"},
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return turtle, metadata
