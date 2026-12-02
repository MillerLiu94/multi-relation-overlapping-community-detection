import json

from fastapi.testclient import TestClient
from rdflib import Graph, Literal, RDF
from rdflib.namespace import FOAF, OWL, RDFS

from app.generation.vocabulary import BLOOD_RELATED_TO, EX
from app.http import routes
from app.main import app


def test_schema_preserves_directional_and_symmetric_kinship_semantics():
    response = TestClient(app).get("/api/schema")
    schema = Graph().parse(data=response.text, format="turtle")
    assert response.status_code == 200
    assert (EX.biologicalSiblingOf, RDF.type, OWL.SymmetricProperty) in schema
    assert (EX.biologicalSiblingOf, RDFS.subPropertyOf, BLOOD_RELATED_TO) in schema
    assert (EX.biologicalParentOf, RDFS.subPropertyOf, BLOOD_RELATED_TO) in schema
    assert (EX.biologicalParentOf, RDF.type, OWL.SymmetricProperty) not in schema
    assert (BLOOD_RELATED_TO, RDF.type, OWL.SymmetricProperty) in schema


def test_specific_facts_show_their_supertype_and_infer_only_blood(monkeypatch, tmp_path):
    graph = Graph()
    people = {name: EX[f"person/{name}"] for name in "abcdefg"}
    for name, person in people.items():
        graph.add((person, RDF.type, FOAF.Person))
        graph.add((person, FOAF.name, Literal(name.upper())))
    graph.add((people["a"], EX.biologicalSiblingOf, people["b"]))
    graph.add((people["a"], EX.biologicalParentOf, people["c"]))
    graph.add((people["d"], BLOOD_RELATED_TO, people["e"]))
    graph.add((people["f"], EX.adoptiveParentOf, people["g"]))

    (tmp_path / "facts.json").write_text(json.dumps({"id": "facts"}), encoding="utf-8")
    graph.serialize(destination=tmp_path / "facts.ttl", format="turtle")
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    response = TestClient(app).get("/api/datasets/facts/person-relationships")
    assert response.status_code == 200
    relationships = response.json()["relationships"]
    by_type = {item["type"]["id"]: item for item in relationships}

    sibling = by_type[str(EX.biologicalSiblingOf)]
    assert [person["label"] for person in sibling["people"]] == ["A", "B"]
    assert sibling["direction"] == "symmetric"
    assert sibling["category"]["id"] == str(BLOOD_RELATED_TO)
    assert sibling["supercategory"]["id"] == str(EX.biologicalKinshipWith)
    assert {(edge["subject"]["label"], edge["object"]["label"])
            for edge in sibling["inferred_blood"]} == {("A", "B"), ("B", "A")}
    assert sibling["asserted_facts"][0]["predicate"] == str(EX.biologicalSiblingOf)

    parent = by_type[str(EX.biologicalParentOf)]
    assert [person["label"] for person in parent["people"]] == ["A", "C"]
    assert parent["direction"] == "directed"
    assert parent["asserted_facts"][0]["subject"]["label"] == "A"
    assert parent["asserted_facts"][0]["object"]["label"] == "C"
    assert {(edge["subject"]["label"], edge["object"]["label"])
            for edge in parent["inferred_blood"]} == {("A", "C"), ("C", "A")}

    assert len(relationships) == 3
    blood = by_type[str(BLOOD_RELATED_TO)]
    assert {person["label"] for person in blood["people"]} == {"D", "E"}
    assert blood["category"]["id"] == str(EX.biologicalKinshipWith)
    assert not any({person["label"] for person in item["people"]} == {"F", "G"}
                   for item in relationships)
    assert not any(item["type"]["id"] == str(BLOOD_RELATED_TO) and
                   {person["label"] for person in item["people"]} in ({"A", "B"}, {"A", "C"})
                   for item in relationships)
