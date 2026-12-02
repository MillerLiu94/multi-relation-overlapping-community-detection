"""Rule and strategy selection at the relationship analysis HTTP boundary."""
import json
from hashlib import sha256

from fastapi.testclient import TestClient
from rdflib import Graph, RDF

from app.generation.vocabulary import EX, FOAF
from app.http import routes
from app.main import app


def test_analysis_selects_independent_rule_and_strategy_versions(monkeypatch, tmp_path):
    (tmp_path / "study.json").write_text(json.dumps({
        "id": "study", "generation_status": {"friends": "generated", "blood": "generated"},
    }), encoding="utf-8")
    graph = Graph()
    for person in (EX.Alice, EX.Bob):
        graph.add((person, RDF.type, FOAF.Person))
    graph.serialize(destination=tmp_path / "study.ttl", format="turtle")
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    client = TestClient(app)
    url = "/api/datasets/study/relationship-analysis"

    default = client.get(url).json()
    assert default["rule_version"] == "shared-participation-v1"
    assert default["strategy_version"] == "fixed-r1-r4-v1"
    schema = client.get("/api/person-relationship-rules/shared-participation-v1/schema").json()
    assert default["schema_version"] == sha256(schema["turtle"].encode("utf-8")).hexdigest()
    selected = client.get(url, params={
        "data_version": default["data_version"],
        "rule_version": "shared-participation-v1",
        "strategy_version": "fixed-r1-r4-v1",
        "weight_version": default["weight_profile"]["id"],
    }).json()
    assert selected == default


def test_analysis_rejects_unavailable_or_incompatible_versions(monkeypatch, tmp_path):
    (tmp_path / "study.json").write_text('{"id":"study"}', encoding="utf-8")
    Graph().serialize(destination=tmp_path / "study.ttl", format="turtle")
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    client = TestClient(app)
    url = "/api/datasets/study/relationship-analysis"

    unavailable_rule = client.get(url, params={"rule_version": "missing"})
    assert unavailable_rule.status_code == 422
    assert "規則版本" in unavailable_rule.json()["detail"]
    incompatible = client.get(url, params={"rule_version": "shared-course-v1"})
    assert incompatible.status_code == 422
    assert "R1–R4" in incompatible.json()["detail"]
    unavailable_strategy = client.get(url, params={"strategy_version": "missing"})
    assert unavailable_strategy.status_code == 422
    assert "策略版本" in unavailable_strategy.json()["detail"]
