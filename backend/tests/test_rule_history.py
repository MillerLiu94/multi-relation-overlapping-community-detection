"""Historical relationship rules recalculate against retained source snapshots."""
import json

from fastapi.testclient import TestClient
from rdflib import Graph, Literal, RDF, URIRef

from app.datasets.store import DatasetStore
from app.generation.vocabulary import AIISO, BIOLOGICAL_PARENT_OF, ENROLLED_IN, EX, FOAF
from app.generation.config import GenerationConfig
from app.http import routes
from app.main import app
from app.ontology.relationship_rules_v1 import person_relationships as frozen_v1
from app.ontology.shared_participation import person_relationships as current_projection


def source_graph():
    graph = Graph()
    alice, bob = EX["person/alice"], EX["person/bob"]
    course, club = EX["course/shared"], EX["community/shared"]
    for person in (alice, bob):
        graph.add((person, RDF.type, FOAF.Person))
        graph.add((person, FOAF.name, Literal(str(person).rsplit("/", 1)[-1])))
        graph.add((person, ENROLLED_IN, course))
    graph.add((course, RDF.type, AIISO.Course))
    graph.add((course, FOAF.name, Literal("Shared course")))
    graph.add((club, RDF.type, FOAF.Group))
    graph.add((club, FOAF.name, Literal("Shared club")))
    graph.add((club, FOAF.member, alice))
    graph.add((club, FOAF.member, bob))
    return graph, alice, bob, course, club


def test_rule_and_data_snapshot_can_be_selected_independently(monkeypatch, tmp_path):
    graph, alice, bob, course, club = source_graph()
    graph.add((EX["person/alice"], EX["unrelated"], Literal("snapshot one")))
    graph.serialize(destination=tmp_path / "study.ttl", format="turtle")
    (tmp_path / "study.json").write_text(json.dumps({"id": "study"}), encoding="utf-8")
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    client = TestClient(app)

    first = client.get("/api/datasets/study/person-relationships").json()
    old_data_version = first["data_version"]
    assert first["rule_version"] == "shared-participation-v1"
    assert first["recorded_rule_version"] == "unknown"
    assert {item["type"]["label"] for item in first["relationships"]} == {"共同修課", "共同社團"}

    graph.remove((club, FOAF.member, bob))
    graph.remove((EX["person/bob"], ENROLLED_IN, course))
    graph.serialize(destination=tmp_path / "study.ttl", format="turtle")
    latest = client.get("/api/datasets/study/person-relationships").json()
    assert latest["data_version"] != old_data_version
    assert latest["relationships"] == []

    historical = client.get("/api/datasets/study/person-relationships", params={
        "data_version": old_data_version,
    }).json()
    assert {item["type"]["label"] for item in historical["relationships"]} == {"共同修課", "共同社團"}
    old_rule = client.get("/api/datasets/study/person-relationships", params={
        "rule_version": "shared-course-v1",
        "data_version": old_data_version,
    }).json()
    assert [item["type"]["label"] for item in old_rule["relationships"]] == ["共同修課"]
    assert old_rule["relationships"][0]["evidence"][0]["id"] == str(course)
    assert old_rule["generation_status"] == {}
    assert old_rule["available_data_versions"] == latest["available_data_versions"]
    tables = client.get("/api/datasets/study/tables").json()
    assert set(tables) == {"people", "courses", "communities", "enrollment", "teaching", "membership"}


def test_rule_catalog_exposes_versioned_schema_and_rejects_missing_inputs(monkeypatch, tmp_path):
    graph, _, _, _, _ = source_graph()
    graph.serialize(destination=tmp_path / "study.ttl", format="turtle")
    (tmp_path / "study.json").write_text(json.dumps({"id": "study"}), encoding="utf-8")
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    client = TestClient(app)

    catalog = client.get("/api/person-relationship-rules").json()
    assert [rule["id"] for rule in catalog] == ["shared-course-v1", "shared-participation-v1"]
    schema = client.get("/api/person-relationship-rules/shared-course-v1/schema")
    assert schema.status_code == 200
    assert "ex:sharedCourseWith" in schema.json()["turtle"]
    assert "ex:sharedCommunityWith" not in schema.json()["turtle"]
    assert client.get("/api/datasets/study/person-relationships",
                      params={"rule_version": "missing"}).status_code == 422
    assert client.get("/api/datasets/study/person-relationships",
                      params={"data_version": "missing"}).status_code == 404


def test_new_dataset_records_the_default_rule_version(tmp_path):
    metadata = DatasetStore(tmp_path).create(GenerationConfig())
    assert metadata["person_relationship_rule_version"] == "shared-participation-v1"


def test_frozen_v1_keeps_the_released_relationship_semantics():
    graph, alice, bob, _, _ = source_graph()
    graph.add((alice, URIRef("http://purl.org/vocab/relationship/friendOf"), bob))
    graph.add((alice, BIOLOGICAL_PARENT_OF, bob))
    metadata = {"person_relationship_rule_version": "shared-participation-v1",
                "generation_status": {"friends": "generated", "blood": "generated"}}
    assert frozen_v1(graph, metadata) == current_projection(graph, metadata)


def test_unreadable_source_is_not_reported_as_a_completed_recalculation(monkeypatch, tmp_path):
    (tmp_path / "broken.json").write_text(json.dumps({"id": "broken"}), encoding="utf-8")
    (tmp_path / "broken.ttl").write_text("invalid turtle {", encoding="utf-8")
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    response = TestClient(app).get("/api/datasets/broken/person-relationships")
    assert response.status_code == 422
    assert "無法使用資料版本" in response.json()["detail"]
