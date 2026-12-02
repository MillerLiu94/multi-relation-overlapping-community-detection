"""The analysis API preserves evidence, versions, and per-type pair interpretation."""
import json
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from rdflib import Graph, Literal, RDF

from app.generation.vocabulary import (
    AIISO, BIOLOGICAL_PARENT_OF, BIOLOGICAL_SIBLING_OF, BLOOD_RELATED_TO,
    ENROLLED_IN, EX, FOAF, STUDENT, TEACHER, TEACHES_COURSE,
)
from app.http import routes
from app.main import app
from app.ontology.friends import FRIEND_OF
from app.relationship_analysis.weights import save_weights


@pytest.fixture
def api(monkeypatch, tmp_path):
    store = routes.DatasetStore(tmp_path)
    monkeypatch.setattr(routes, "store", store)
    return TestClient(app), store


def source(directory, metadata):
    (directory / "study.json").write_text(json.dumps(metadata), encoding="utf-8")
    graph = Graph()
    alice, bob, teacher = EX.Alice, EX.Bob, EX.TeacherOnly
    for person in (alice, bob, teacher):
        graph.add((person, RDF.type, FOAF.Person))
    graph.add((alice, RDF.type, STUDENT))
    graph.add((bob, RDF.type, STUDENT))
    graph.add((teacher, RDF.type, TEACHER))
    for course in (EX.Databases, EX.Semantics):
        graph.add((course, RDF.type, AIISO.Course))
        graph.add((alice, ENROLLED_IN, course))
        graph.add((bob, ENROLLED_IN, course))
        graph.add((teacher, TEACHES_COURSE, course))
    for group in (EX.MusicClub, EX.StudyClub):
        graph.add((group, RDF.type, FOAF.Group))
        graph.add((group, FOAF.member, alice))
        graph.add((group, FOAF.member, bob))
    return graph


def read(client, directory, graph, **params):
    graph.serialize(destination=directory / "study.ttl", format="turtle")
    response = client.get("/api/datasets/study/relationship-analysis", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_fixed_levels_keep_all_facts_and_preserve_original_direction(api):
    client, store = api
    graph = source(store.directory, {"generation_status": {"friends": "generated", "blood": "generated"}})
    graph.add((EX.Alice, FRIEND_OF, EX.Bob))
    graph.add((EX.Bob, FRIEND_OF, EX.Alice))
    graph.add((EX.Alice, BLOOD_RELATED_TO, EX.Bob))
    graph.add((EX.Alice, BIOLOGICAL_SIBLING_OF, EX.Bob))
    graph.add((EX.Bob, BIOLOGICAL_PARENT_OF, EX.Alice))
    result = read(client, store.directory, graph)
    assert result["complete"] and not result["issues"]
    rows = result["relationships"]
    assert [row["type"] for row in rows] == ["R1", "R2", "R3", "R4"]
    assert [row["weight"] for row in rows] == [1, 2, 3, 5]
    assert [len(row["evidence"]) for row in rows] == [2, 2, 2, 3]
    assert [item["entity"]["id"] for item in rows[0]["evidence"]] == [str(EX.Databases), str(EX.Semantics)]
    assert all(fact["subject"] == item["entity"] and fact["predicate"] == str(FOAF.member)
               for item in rows[1]["evidence"] for fact in item["facts"])
    parent = next(item["facts"][0] for item in rows[3]["evidence"]
                  if item["facts"][0]["predicate"] == str(BIOLOGICAL_PARENT_OF))
    assert (parent["subject"]["id"], parent["object"]["id"]) == (str(EX.Bob), str(EX.Alice))
    assert result["binary_relations"] == {
        "people": [str(EX.Alice), str(EX.Bob), str(EX.TeacherOnly)],
        "pairs": {kind: [[str(EX.Alice), str(EX.Bob)]] for kind in ("R1", "R2", "R3", "R4")},
        "symmetric": True,
        "absence_interpretation": {kind: 0 for kind in ("R1", "R2", "R3", "R4")},
    }


def test_unknown_and_invalid_facts_leave_known_evidence_available(api):
    client, store = api
    graph = source(store.directory, {"generator_version": "1.3.1"})
    graph.add((EX.Alice, FRIEND_OF, EX.Alice))
    graph.add((EX.MissingPerson, FRIEND_OF, EX.Bob))
    graph.add((EX.TeacherOnly, ENROLLED_IN, EX.Semantics))
    graph.add((EX.TeacherOnly, EX.sharedCourseWith, EX.Alice))
    graph.add((EX.Alice, EX.adoptiveParentOf, EX.TeacherOnly))
    graph.add((EX.Alice, FOAF.name, Literal("Alice")))
    result = read(client, store.directory, graph)
    assert not result["complete"]
    assert result["incomplete_types"] == ["R1", "R2", "R3", "R4"]
    assert result["coverage"]["R3"] == result["coverage"]["R4"] == "not_generated"
    assert result["absence_interpretation"] == {
        "R1": "unknown", "R2": "unknown", "R3": "unknown", "R4": "unknown",
    }
    assert {row["type"] for row in result["relationships"]} == {"R1", "R2"}
    assert sorted(issue["code"] for issue in result["issues"]) == [
        "invalid_endpoint", "invalid_endpoint", "missing_evidence", "self_relation",
        "unknown_relationship_scope",
    ]


def test_type_specific_issue_only_makes_that_types_missing_pairs_unknown(api):
    client, store = api
    graph = source(store.directory, {
        "generation_status": {"friends": "generated", "blood": "generated"},
    })
    graph.add((EX.Alice, FRIEND_OF, EX.Alice))
    result = read(client, store.directory, graph)
    assert result["absence_interpretation"] == {
        "R1": 0, "R2": 0, "R3": "unknown", "R4": 0,
    }
    assert result["incomplete_types"] == ["R3"]
    assert not result["complete"]


def test_unknown_relationship_scope_keeps_all_missing_pairs_unknown(api):
    client, store = api
    graph = source(store.directory, {
        "generation_status": {"friends": "generated", "blood": "generated"},
    })
    graph.add((EX.Alice, EX.kinOf, EX.TeacherOnly))
    result = read(client, store.directory, graph)
    assert result["absence_interpretation"] == {
        kind: "unknown" for kind in ("R1", "R2", "R3", "R4")
    }
    assert result["incomplete_types"] == ["R1", "R2", "R3", "R4"]
    assert result["issues"][-1]["affects"] is None


def test_generated_zero_and_weights_can_replay_a_saved_dataset_version(api):
    client, store = api
    zeros = {"minimum": 0, "maximum": 0}
    created = client.post("/api/datasets", json={"friends": zeros, "blood": zeros}).json()
    rdf = store.directory / f"{created['id']}.ttl"
    metadata = rdf.with_suffix(".json")
    original, original_metadata = rdf.read_bytes(), metadata.read_bytes()
    url = f"/api/datasets/{created['id']}/relationship-analysis"
    baseline = client.get(url).json()
    assert baseline["complete"] and not baseline["incomplete_types"]
    assert baseline["binary_relations"]["pairs"]["R3"] == baseline["binary_relations"]["pairs"]["R4"] == []
    assert baseline["absence_interpretation"] == {kind: 0 for kind in ("R1", "R2", "R3", "R4")}
    assert baseline["generation"]["seed"] == created["config"]["seed"]
    assert baseline["data_version"] == sha256(original).hexdigest()
    assert len(baseline["schema_version"]) == 64

    payload = {"weights": {"R1": 0.25, "R2": 4, "R3": 7, "R4": 8}}
    saved = client.post("/api/relationship-weights", json=payload)
    assert saved.status_code == 201
    profile = saved.json()
    assert client.post("/api/relationship-weights", json=payload).json() == profile
    assert client.get("/api/relationship-weights").json() == [baseline["weight_profile"], profile]
    reweighted = client.get(url, params={"weight_version": profile["id"]}).json()
    assert reweighted["weight_profile"] == profile
    assert {row["weight"] for row in reweighted["relationships"]} <= {0.25, 4}
    assert reweighted["binary_relations"] == baseline["binary_relations"]
    assert rdf.read_bytes() == original and metadata.read_bytes() == original_metadata

    rdf.write_bytes(original + b"\n# updated source\n")
    assert client.get(url).json()["data_version"] != baseline["data_version"]
    replay = client.get(url, params={"data_version": baseline["data_version"],
                                     "weight_version": profile["id"]}).json()
    assert replay["relationships"] == reweighted["relationships"]
    assert replay["data_version"] == baseline["data_version"]
    assert client.get(url, params={"weight_version": "missing"}).status_code == 404
    assert client.get(url, params={"data_version": "missing"}).status_code == 404
    snapshot = store.directory / "versions" / created["id"] / (baseline["data_version"] + ".ttl")
    snapshot.write_bytes(original + b"\n# invalid snapshot id\n")
    rejected = client.get(url, params={"data_version": baseline["data_version"]})
    assert rejected.status_code == 422
    assert "不一致" in rejected.json()["detail"]


@pytest.mark.parametrize("invalid", [0, -1, True, "2", None, 10**400])
def test_invalid_weight_values_are_rejected(api, invalid):
    client, _ = api
    response = client.post("/api/relationship-weights", json={
        "weights": {"R1": invalid, "R2": 2, "R3": 3, "R4": 5},
    })
    assert response.status_code == 422
    assert "R1" in response.json()["detail"]
    assert len(client.get("/api/relationship-weights").json()) == 1


def test_weight_profile_keys_and_concurrent_saves(api):
    client, store = api
    assert client.post("/api/relationship-weights", json={"weights": {"R1": 1}}).status_code == 422
    weights = {"R1": 2, "R2": 2, "R3": 3, "R4": 5}
    assert client.post("/api/relationship-weights", json={"weights": {**weights, "R5": 1}}).status_code == 422
    with ThreadPoolExecutor(max_workers=6) as executor:
        profiles = list(executor.map(lambda _: save_weights(store, weights), range(12)))
    assert len({entry["id"] for entry in profiles}) == 1
    assert client.get("/api/relationship-weights").json()[1:] == profiles[:1]
