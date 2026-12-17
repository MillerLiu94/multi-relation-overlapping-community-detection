"""正式 E5 輸入檢核 API 測試共用的測試夾具。"""
import json
from pathlib import Path
from shutil import copyfile

from fastapi.testclient import TestClient
from rdflib import Graph, Literal, RDF, URIRef

from app.generation.vocabulary import AIISO, EX, FOAF
from app.http import routes
from app.lattices.service import create as create_lattices
from app.main import app

DATASET = "/api/datasets/study"
EXPERIMENTS = DATASET + "/relationship-analysis/experiments"
BASE = "https://example.org/rca-five/"
FRIEND_OF = URIRef("http://purl.org/vocab/relationship/friendOf")
FIXTURES = Path(__file__).parent / "fixtures"
AE_DATASET = "/api/datasets/aecommunity"
AE_EXPERIMENTS = AE_DATASET + "/relationship-analysis/experiments"
AE_EX = "https://example.org/ae-community/"


def people():
    return {name: URIRef(BASE + name) for name in "PQRST"}


def five_graph(*, shared_attribute=True, relations=True, extra=None, names=None):
    graph = Graph()
    person = people()
    labels = names or {}
    for name, uri in person.items():
        graph.add((uri, RDF.type, FOAF.Person))
        graph.add((uri, FOAF.name, Literal(labels.get(name, name))))
    graph.add((URIRef(BASE + "course"), RDF.type, AIISO.Course))
    graph.add((URIRef(BASE + "club"), RDF.type, FOAF.Group))
    if shared_attribute:
        interest = URIRef("https://example.org/national-science/value/人工智慧")
        for name in "PQR":
            graph.add((person[name], FOAF.topic_interest, interest))
    if relations:
        for first, second in ("PQ", "QR", "RS"):
            graph.add((person[first], FRIEND_OF, person[second]))
        graph.add((person["P"], EX.bloodRelatedTo, person["T"]))
    if extra is not None:
        extra(graph, person)
    return graph


def setup_study(monkeypatch, tmp_path, graph, metadata=None):
    content = {
        "id": "study",
        "generator_version": "1.6.0",
        "generation_status": {"friends": "generated", "blood": "generated"},
    }
    if metadata:
        content.update(metadata)
    (tmp_path / "study.json").write_text(
        json.dumps(content, ensure_ascii=False), encoding="utf-8")
    graph.serialize(destination=tmp_path / "study.ttl", format="turtle")
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    client = TestClient(app)
    validation = client.post(DATASET + "/validations")
    assert validation.status_code == 201, validation.text
    assert validation.json()["passed"], validation.text
    create_lattices(routes.store, "study")
    return client, validation.json()["version"]


def e5_payload(version=None, **overrides):
    payload = {
        "mode": "E5", "thresholds": [0.5], "minimum_size": 3,
        "events": [], "start_date": "2026-01-01", "end_date": "2026-01-31",
        "observation_coverage": "complete",
    }
    if version is not None:
        payload["data_version"] = version
    payload.update(overrides)
    return payload


def create_e5(client, payload):
    response = client.post(EXPERIMENTS, json=payload)
    assert response.status_code == 201, response.text
    record = response.json()
    fetched = client.get(f"{EXPERIMENTS}/{record['id']}")
    assert fetched.status_code == 200, fetched.text
    assert fetched.json() == record
    return record


def create_e5_for_version(client, version, **overrides):
    response = client.post(AE_EXPERIMENTS, json=e5_payload(version, **overrides))
    assert response.status_code == 201, response.text
    record = response.json()
    fetched = client.get(f"{AE_EXPERIMENTS}/{record['id']}")
    assert fetched.status_code == 200 and fetched.json() == record
    return record


def setup_aecommunity(monkeypatch, tmp_path):
    for name in ("aecommunity.ttl", "aecommunity.json"):
        copyfile(FIXTURES / name, tmp_path / name)
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    client = TestClient(app)
    validation = client.post(AE_DATASET + "/validations").json()
    assert validation["passed"]
    create_lattices(routes.store, "aecommunity")
    return client, tmp_path, validation["version"]
