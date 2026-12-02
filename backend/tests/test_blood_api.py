"""Blood generation and viewing through the saved dataset API."""
import json
from collections import Counter

import pytest
from fastapi.testclient import TestClient
from rdflib import Graph, Literal, RDF, URIRef
from rdflib.namespace import FOAF

from app.generation.vocabulary import BLOOD_RELATED_TO, EX, STUDENT, TEACHER
from app.http import routes
from app.main import app

FRIEND = "http://purl.org/vocab/relationship/friendOf"


@pytest.fixture
def client_and_store(monkeypatch, tmp_path):
    store = routes.DatasetStore(tmp_path)
    monkeypatch.setattr(routes, "store", store)
    return TestClient(app), store


def create(client, blood=None, friends=None, **overrides):
    payload = {"students": 3, "teachers": 2, "overlapping_people": 1,
               "courses": 0, "communities": 0, "seed": 42, **overrides}
    for key, value in (("blood", blood), ("friends", friends)):
        if value is not None:
            payload[key] = {"minimum": value[0], "maximum": value[1]}
    return client.post("/api/datasets", json=payload)


def pairs(graph, predicate=BLOOD_RELATED_TO):
    edges = list(graph.subject_objects(predicate))
    normalized = {tuple(sorted((str(a), str(b)))) for a, b in edges}
    assert all(a != b for a, b in edges)
    assert len(normalized) == len(edges)
    return normalized


def test_default_settings_save_reload_and_reproduce_blood_relations(client_and_store):
    client, store = client_and_store
    response = create(client)
    assert response.status_code == 201, response.text
    metadata = response.json()
    assert metadata["config"]["blood"] == {"minimum": 0, "maximum": 2}
    assert metadata["generation_status"]["blood"] == "generated"
    graph, persisted = store.load(metadata["id"])
    assert persisted == metadata
    assert not list(graph.triples((None, EX.biologicalSiblingOf, None)))
    assert not list(graph.triples((None, EX.biologicalParentOf, None)))
    people = set(graph.subjects(RDF.type, FOAF.Person))
    degrees = Counter(person for pair in pairs(graph) for person in pair)
    assert all(0 <= degrees[str(person)] <= 2 for person in people)
    again = client.post("/api/datasets", json=metadata["config"])
    second_graph, _ = store.load(again.json()["id"])
    assert set(second_graph) == set(graph)
    view = client.get(f"/api/datasets/{metadata['id']}/person-relationships").json()
    blood = [r for r in view["relationships"] if r["type"]["id"] == str(BLOOD_RELATED_TO)]
    assert len(blood) == len(pairs(graph))
    assert all(r["category"]["id"] == str(EX.biologicalKinshipWith) for r in blood)


def test_custom_degree_and_overlapping_student_teacher_are_honored(client_and_store):
    client, store = client_and_store
    response = create(client, (1, 1))
    assert response.status_code == 201, response.text
    graph, _ = store.load(response.json()["id"])
    people = set(graph.subjects(RDF.type, FOAF.Person))
    degrees = Counter(person for pair in pairs(graph) for person in pair)
    assert all(degrees[str(person)] == 1 for person in people)
    assert len(set(graph.subjects(RDF.type, STUDENT)) &
               set(graph.subjects(RDF.type, TEACHER))) == 1
    odd = create(client, (1, 2), students=3, teachers=0, overlapping_people=0)
    assert odd.status_code == 201, odd.text
    odd_graph, _ = store.load(odd.json()["id"])
    odd_people = set(odd_graph.subjects(RDF.type, FOAF.Person))
    odd_degrees = Counter(person for pair in pairs(odd_graph) for person in pair)
    assert all(1 <= odd_degrees[str(person)] <= 2 for person in odd_people)


def test_blood_is_independent_of_friend_settings_and_can_overlap(client_and_store):
    client, store = client_and_store
    first, second = create(client, (1, 1)), create(client, (1, 1), friends=(0, 0))
    graph_a, _ = store.load(first.json()["id"])
    graph_b, _ = store.load(second.json()["id"])
    assert pairs(graph_a) == pairs(graph_b)

    overlap = create(client, (1, 1), friends=(1, 1), students=2, teachers=1,
                     overlapping_people=1)
    graph, _ = store.load(overlap.json()["id"])
    assert pairs(graph) == pairs(graph, URIRef(FRIEND))
    shown = client.get(f"/api/datasets/{overlap.json()['id']}/person-relationships").json()
    types = {item["type"]["id"] for item in shown["relationships"]}
    assert str(BLOOD_RELATED_TO) in types and FRIEND in types


def test_zero_and_above_capacity_bounds_are_valid_generated_empty(client_and_store):
    client, store = client_and_store
    for bounds in ((0, 0), (0, 99)):
        response = create(client, bounds, students=1, teachers=0, overlapping_people=0)
        assert response.status_code == 201, response.text
        metadata = response.json()
        graph, _ = store.load(metadata["id"])
        assert not pairs(graph)
        view = client.get(f"/api/datasets/{metadata['id']}/person-relationships").json()
        assert view["generation_status"]["blood"] == "generated"
        assert not [r for r in view["relationships"] if r["type"]["id"] == str(BLOOD_RELATED_TO)]


def test_impossible_bounds_report_reason_without_saving(client_and_store):
    client, store = client_and_store
    for bounds, counts in (((2, 2), {"students": 2}), ((1, 1), {"students": 3})):
        response = create(client, bounds, teachers=0, overlapping_people=0, **counts)
        assert response.status_code == 422
        assert "血緣" in response.json()["detail"]
    assert store.list() == []


def test_legacy_status_and_duplicate_reverse_facts(client_and_store):
    client, store = client_and_store
    a, b = EX["person/a"], EX["person/b"]
    graph = Graph()
    for person in (a, b):
        graph.add((person, RDF.type, FOAF.Person))
        graph.add((person, FOAF.name, Literal(str(person))))
    graph.add((a, BLOOD_RELATED_TO, b))
    graph.add((b, BLOOD_RELATED_TO, a))
    graph.add((a, BLOOD_RELATED_TO, a))
    graph.serialize(destination=store.directory / "current.ttl", format="turtle")
    (store.directory / "current.json").write_text(json.dumps({
        "id": "current", "generator_version": "1.5.0",
        "generation_status": {"friends": "generated", "blood": "generated"},
    }), encoding="utf-8")
    view = client.get("/api/datasets/current/person-relationships").json()
    assert view["generation_status"]["blood"] == "generated"
    assert len([r for r in view["relationships"] if r["type"]["id"] == str(BLOOD_RELATED_TO)]) == 1

    legacy = Graph()
    legacy.add((a, RDF.type, FOAF.Person))
    legacy.serialize(destination=store.directory / "old.ttl", format="turtle")
    path = store.directory / "old.json"
    path.write_text(json.dumps({"id": "old", "generator_version": "1.3.1"}), encoding="utf-8")
    view = client.get("/api/datasets/old/person-relationships").json()
    assert view["generation_status"]["blood"] == "not_generated"
    path.write_text(json.dumps({"id": "old"}), encoding="utf-8")
    assert client.get("/api/datasets/old/person-relationships").json()["generation_status"]["blood"] == "unknown"
