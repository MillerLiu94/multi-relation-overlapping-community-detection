"""HTTP contract for on-demand R1-R4 person context matrices."""
import json

import pytest
from fastapi.testclient import TestClient
from rdflib import Graph, Literal, RDF

from app.generation.vocabulary import AIISO, BLOOD_RELATED_TO, ENROLLED_IN, EX, FOAF, STUDENT
from app.http import routes
from app.main import app


@pytest.fixture
def analysis(monkeypatch, tmp_path):
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    graph = Graph()
    people = [EX.Alice, EX.Bob, EX.SameName1, EX.SameName2, EX.Isolated]
    for person in people:
        graph.add((person, RDF.type, FOAF.Person))
    graph.add((EX.Alice, RDF.type, STUDENT))
    graph.add((EX.Bob, RDF.type, STUDENT))
    graph.add((EX.Course, RDF.type, AIISO.Course))
    for person in (EX.Alice, EX.Bob):
        graph.add((person, ENROLLED_IN, EX.Course))
    graph.add((EX.Alice, BLOOD_RELATED_TO, EX.SameName1))
    graph.add((EX.Bob, BLOOD_RELATED_TO, EX.SameName2))
    graph.add((EX.SameName1, FOAF.name, Literal("同名人物")))
    graph.add((EX.SameName2, FOAF.name, Literal("同名人物")))
    graph.serialize(destination=tmp_path / "study.ttl", format="turtle")
    (tmp_path / "study.json").write_text(json.dumps({"generation_status": {
        "friends": "unknown", "blood": "unknown"}}), encoding="utf-8")
    client = TestClient(app)
    response = client.get("/api/datasets/study/relationship-analysis")
    assert response.status_code == 200, response.text
    return client, response.json()


def test_four_symmetric_matrices_follow_analysis_rca_and_distance_interpretation(analysis):
    client, export = analysis
    response = client.post("/api/relationship-analysis/person-context-matrices",
                           json={"analysis_export": export})
    assert response.status_code == 200, response.text
    result = response.json()
    matrices = {item["type"]: item for item in result["matrices"]}
    people = sorted(export["binary_relations"]["people"])
    assert set(matrices) == {"R1", "R2", "R3", "R4"}
    assert all(item["row_people"] == item["column_people"] == people
               for item in matrices.values())
    assert result["source_analysis_version"]["schema_version"] == export["schema_version"]
    identities = {item["uri"]: item["label"] for item in result["people"]}
    same_name = [uri for uri, label in identities.items() if label == "同名人物"]
    assert len(same_name) == 2 and same_name[0] != same_name[1]
    assert str(EX.Isolated) in people

    def cell(kind, first, second):
        axis = matrices[kind]["row_people"]
        return matrices[kind]["values"][axis.index(first)][axis.index(second)]

    def assert_symmetric(matrix):
        values = matrix["values"]
        assert values == [list(column) for column in zip(*values)]

    for matrix in matrices.values():
        assert_symmetric(matrix)
    assert set(value for row in matrices["R2"]["values"] for value in row) == {0}
    assert cell("R1", str(EX.Alice), str(EX.Bob)) == 1
    assert cell("R3", str(EX.Alice), str(EX.Bob)) == "unknown"
    assert cell("R4", str(EX.Alice), str(EX.SameName1)) == 1
    assert cell("R4", str(EX.Alice), str(EX.Bob)) == "unknown"

    handoff = client.post("/api/relationship-analysis/rca-input", json={
        "analysis_export": export, "selected_types": ["R1", "R2", "R3", "R4"]}).json()
    assert handoff["used_types"] == ["R1", "R2"]
    assert handoff["binary_relations"]["pairs"]["R4"] == [
        [str(EX.Alice), str(EX.SameName1)], [str(EX.Bob), str(EX.SameName2)]]

    def distance(kind, pair):
        answer = client.post("/api/relationship-analysis/single-type-distance", json={
            "analysis_export": export, "selected_type": kind,
            "start_date": "2026-01-01", "end_date": "2026-01-31",
            "observation_coverage": "complete"})
        assert answer.status_code == 200, answer.text
        return next(row for row in answer.json()["results"] if row["people"] == pair)

    pair_ab = [str(EX.Alice), str(EX.Bob)]
    pair_ac = [str(EX.Alice), str(EX.SameName1)]
    assert distance("R1", pair_ab)["status"] == "calculated"
    assert distance("R2", pair_ab)["status"] == "no_direct_relationship"
    assert distance("R3", pair_ab)["status"] == "insufficient_data"
    assert distance("R4", pair_ac)["status"] == "calculated"
