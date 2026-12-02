"""Known-answer checks for RDF projections and the persisted API workflow."""
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from rdflib import Graph

from app.formal_contexts.tables import convert_dataset
from app.http import routes
from app.main import app


FIXTURE = Path(__file__).parent / "fixtures" / "reference.ttl"


def test_reference_dataset_matches_six_known_binary_tables():
    graph = Graph().parse(FIXTURE, format="turtle")
    tables = convert_dataset(graph)
    assert set(tables) == {"people", "courses", "communities", "enrollment", "teaching", "membership"}
    assert tables["people"].rows == ["林小明", "陳老師"]
    assert tables["people"].values[0][0] == 1
    assert tables["people"].values[0][2] == 1
    assert tables["courses"].rows == ["知識表示"]
    assert tables["courses"].values[0][tables["courses"].columns.index("difficulty:中級")] == 1
    assert tables["communities"].rows == ["語意網研究室"]
    assert tables["enrollment"].values == [[1], [0]]
    assert tables["teaching"].values == [[0], [1]]
    assert tables["membership"].values == [[1], [0]]


def test_api_create_reload_tables_and_graph_end_to_end(monkeypatch):
    with TemporaryDirectory() as directory:
        monkeypatch.setattr(routes, "store", routes.DatasetStore(Path(directory)))
        client = TestClient(app)
        payload = {"students": 2, "teachers": 1, "overlapping_people": 1,
                   "courses": 2, "communities": 1, "seed": 41}
        created = client.post("/api/datasets", json=payload)
        assert created.status_code == 201
        identifier = created.json()["id"]
        assert [item["id"] for item in client.get("/api/datasets").json()] == [identifier]
        detail = client.get(f"/api/datasets/{identifier}").json()
        assert len(detail["entities"]) == 5
        assert client.get(f"/api/datasets/{identifier}/tables").status_code == 200
        assert set(client.get(f"/api/datasets/{identifier}/tables").json()) == {
            "people", "courses", "communities", "enrollment", "teaching", "membership"}
        graph = client.get(f"/api/datasets/{identifier}/graph").json()
        assert len(graph["nodes"]) == 5
        assert all(edge["from"] in {node["id"] for node in graph["nodes"]} for edge in graph["edges"])
