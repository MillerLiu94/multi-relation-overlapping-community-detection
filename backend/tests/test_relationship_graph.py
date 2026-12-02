"""Graph projection checks for concrete relation kinds and edge direction."""
from rdflib import Graph, Literal, RDF, URIRef

from app.generation.vocabulary import (AIISO, BIOLOGICAL_PARENT_OF,
                                       BIOLOGICAL_SIBLING_OF, BLOOD_RELATED_TO,
                                       ENROLLED_IN, EX, FOAF, TEACHES_COURSE)
from app.http.projections import dataset_graph


def test_graph_includes_seven_kinds_and_deduplicates_symmetric_pairs():
    graph = Graph()
    a, b, teacher = (EX[f"person/{name}"] for name in ("a", "b", "teacher"))
    course, club = EX["course/shared"], EX["community/shared"]
    for person in (a, b, teacher):
        graph.add((person, RDF.type, FOAF.Person))
        graph.add((person, FOAF.name, Literal(str(person).rsplit("/", 1)[-1])))
    graph.add((course, RDF.type, AIISO.Course))
    graph.add((club, RDF.type, FOAF.Group))
    graph.add((a, ENROLLED_IN, course))
    graph.add((b, ENROLLED_IN, course))
    graph.add((teacher, TEACHES_COURSE, course))
    graph.add((club, FOAF.member, a))
    graph.add((club, FOAF.member, b))
    friend = URIRef("http://purl.org/vocab/relationship/friendOf")
    graph.add((a, friend, b))
    graph.add((b, friend, a))
    graph.add((a, BLOOD_RELATED_TO, b))
    graph.add((b, BLOOD_RELATED_TO, a))
    graph.add((a, BIOLOGICAL_SIBLING_OF, teacher))
    graph.add((a, BIOLOGICAL_PARENT_OF, teacher))

    result = dataset_graph(graph, {"generation_status": {"friends": "generated", "blood": "generated"}})
    assert {edge["category"] for edge in result["edges"]} == {
        "enrollment", "teaching", "membership", "shared-course",
        "shared-community", "friend", "blood"}
    pair_edges = [edge for edge in result["edges"]
                  if {edge["from"], edge["to"]} == {str(a), str(b)}]
    assert {edge["category"] for edge in pair_edges} == {
        "shared-course", "shared-community", "friend", "blood"}
    assert len(pair_edges) == 4
    assert all("arrows" not in edge for edge in pair_edges)
    enrollment = next(edge for edge in result["edges"] if edge["category"] == "enrollment")
    teaching = next(edge for edge in result["edges"] if edge["category"] == "teaching")
    assert (enrollment["from"], enrollment["to"], enrollment["arrows"]) == (str(a), str(course), "to")
    assert (teaching["from"], teaching["to"], teaching["arrows"]) == (str(teacher), str(course), "to")
    membership = next(edge for edge in result["edges"] if edge["category"] == "membership")
    assert membership["from"] == str(a) and membership["to"] == str(club)
    kinship = [edge for edge in result["edges"] if {edge["from"], edge["to"]} == {str(a), str(teacher)}]
    assert len(kinship) == 2
    assert len({edge["id"] for edge in kinship}) == 2
    assert {edge["label"] for edge in kinship} == {"生物學手足", "生物學父母"}
    parent = next(edge for edge in kinship if edge["label"] == "生物學父母")
    assert (parent["from"], parent["to"], parent["arrows"]) == (str(a), str(teacher), "to")
    sibling = next(edge for edge in kinship if edge["label"] == "生物學手足")
    assert "arrows" not in sibling
    assert result["generation_status"] == {"friends": "generated", "blood": "generated"}


def test_legacy_graph_marks_uncreated_relations_and_does_not_add_edges():
    graph = Graph()
    a, b, course = EX["person/a"], EX["person/b"], EX["course/shared"]
    for person in (a, b):
        graph.add((person, RDF.type, FOAF.Person))
    graph.add((course, RDF.type, AIISO.Course))
    graph.add((a, ENROLLED_IN, course))
    graph.add((b, ENROLLED_IN, course))

    result = dataset_graph(graph, {"generator_version": "1.1.1"})
    assert result["generation_status"] == {"friends": "not_generated", "blood": "not_generated"}
    assert {edge["category"] for edge in result["edges"]} == {"enrollment", "shared-course"}
    enrollment = next(edge for edge in result["edges"] if edge["category"] == "enrollment")
    assert enrollment["arrows"] == "to"
