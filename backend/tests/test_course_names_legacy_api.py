"""Saved legacy RDF keeps its names, URI identities, checks and lattice results."""
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

import pytest

from app.generation.config import GenerationConfig
from tests.course_name_helpers import client  # noqa: F401


BASE = "https://example.org/national-science/"
COURSES = {f"{BASE}course/0001": "課程 0001",
           f"{BASE}course/0002": "舊版共用課程",
           f"{BASE}course/0003": "舊版共用課程"}
COMMUNITIES = {f"{BASE}community/0001": "社團 0001",
               f"{BASE}community/0002": "舊版共用社團",
               f"{BASE}community/0003": "舊版共用社團"}


@pytest.fixture(params=["1.1.1", "1.3.0"])
def legacy(tmp_path, request):
    names = dict(COMMUNITIES)
    if request.param == "1.3.0":
        # Old generated labels remain valid even when their suffix suggests
        # an interest club while the saved type records a research team.
        names[f"{BASE}community/0001"] = "人工智慧研習社"
    source = Path(__file__).parent / "fixtures" / "reference.ttl"
    turtle = source.read_text(encoding="utf-8").replace('"知識表示"', '"課程 0001"')
    turtle = turtle.replace('"語意網研究室"', f'"{names[f"{BASE}community/0001"]}"')
    turtle += f'''
<{BASE}course/0002> a aiiso:Course ; foaf:name "舊版共用課程" ;
    ex:field <{BASE}value/數學> ; ex:difficulty <{BASE}初級> .
<{BASE}course/0003> a aiiso:Course ; foaf:name "舊版共用課程" ;
    ex:difficulty <{BASE}高級> .
<{BASE}person/0001> ex:enrolledIn <{BASE}course/0002> .
<{BASE}person/0002> ex:teachesCourse <{BASE}course/0003> .
<{BASE}community/0002> a foaf:Group ; foaf:name "舊版共用社團" ;
    ex:communityType <{BASE}興趣社團> ; ex:theme <{BASE}value/音樂> ;
    ex:activity <{BASE}value/工作坊> ;
    foaf:member <{BASE}person/0001>, <{BASE}person/0002> .
<{BASE}community/0003> a foaf:Group ; foaf:name "舊版共用社團" ;
    ex:communityType <{BASE}研究團隊> ; foaf:member <{BASE}person/0002> .
'''
    data = turtle.encode("utf-8")
    metadata = {"id": "legacy", "created_at": "2026-01-01T00:00:00+00:00",
                "generator_version": request.param,
                "config": asdict(GenerationConfig(students=1, teachers=1,
                                                  overlapping_people=0, courses=3,
                                                  communities=3))}
    (tmp_path / "legacy.ttl").write_bytes(data)
    (tmp_path / "legacy.json").write_text(json.dumps(metadata), encoding="utf-8")
    version = sha256(data).hexdigest()
    validation = {"id": "oldcheck", "version": version,
                  "created_at": "2026-01-01T00:00:01+00:00", "issues": [],
                  "incomplete": [], "passed": True}
    checks = tmp_path / "validations" / "legacy"
    checks.mkdir(parents=True)
    (checks / "oldcheck.json").write_text(json.dumps(validation), encoding="utf-8")
    objects = {"people": [f"{BASE}person/0001", f"{BASE}person/0002"],
               "courses": list(COURSES), "communities": list(COMMUNITIES)}
    result = {"id": "oldlattice", "version": version,
              "created_at": "2026-01-01T00:00:02+00:00",
              "lattices": {kind: {"concepts": [
                  {"id": 0, "objects": uris, "attributes": [], "upper": [], "lower": []}]}
                  for kind, uris in objects.items()}}
    results = tmp_path / "lattices" / "legacy"
    results.mkdir(parents=True)
    (results / "oldlattice.json").write_text(json.dumps(result), encoding="utf-8")
    return metadata, data, validation, result, names


def test_legacy_names_and_distinct_uris_survive_detail_tables_and_graph(client, legacy):
    metadata, _, _, _, names = legacy
    response = client.get("/api/datasets/legacy")
    assert response.status_code == 200
    detail = response.json()
    assert all(detail[key] == value for key, value in metadata.items())
    assert {entity["id"]: entity["label"] for entity in detail["entities"]
            if entity["type"] == "course"} == COURSES
    assert {entity["id"]: entity["label"] for entity in detail["entities"]
            if entity["type"] == "community"} == names
    communities = {entity["id"]: entity["properties"] for entity in detail["entities"]
                   if entity["type"] == "community"}
    assert communities[f"{BASE}community/0001"]["主題"] == ["人工智慧"]
    assert communities[f"{BASE}community/0001"]["社團類型"] == ["研究團隊"]
    assert communities[f"{BASE}community/0002"]["主題"] == ["音樂"]
    assert "主題" not in communities[f"{BASE}community/0003"]
    tables = client.get("/api/datasets/legacy/tables").json()
    assert set(tables) == {"people", "courses", "communities", "enrollment",
                           "teaching", "membership"}
    assert {entity["uri"]: entity["label"]
            for entity in tables["courses"]["row_entities"]} == COURSES
    assert len(tables["courses"]["values"]) == 3
    assert len(tables["courses"]["columns"]) == 12
    assert {entity["uri"]: entity["label"]
            for entity in tables["communities"]["row_entities"]} == names
    assert len(tables["communities"]["columns"]) == 12
    assert tables["communities"]["values"] == [
        [1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0],
        [0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0],
        [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    ]
    for relation in ("enrollment", "teaching"):
        assert {entity["uri"]: entity["label"]
                for entity in tables[relation]["column_entities"]} == COURSES
        assert tables[relation]["columns"] == list(COURSES.values())
    assert tables["enrollment"]["values"] == [[1, 1, 0], [0, 0, 0]]
    assert tables["teaching"]["values"] == [[0, 0, 0], [1, 0, 1]]
    assert {entity["uri"]: entity["label"]
            for entity in tables["membership"]["column_entities"]} == names
    assert tables["membership"]["columns"] == list(names.values())
    assert tables["membership"]["values"] == [[1, 1, 0], [0, 1, 1]]
    graph = client.get("/api/datasets/legacy/graph").json()
    assert {node["id"]: node["label"] for node in graph["nodes"]
            if node["group"] == "course"} == COURSES
    assert {node["id"]: node["label"] for node in graph["nodes"]
            if node["group"] == "community"} == names
    assert len(graph["nodes"]) == 8
    assert {(edge["from"], edge["to"]) for edge in graph["edges"]
            if edge["label"] == "membership"} == {
        (f"{BASE}person/0001", f"{BASE}community/0001"),
        (f"{BASE}person/0001", f"{BASE}community/0002"),
        (f"{BASE}person/0002", f"{BASE}community/0002"),
        (f"{BASE}person/0002", f"{BASE}community/0003"),
    }


def test_legacy_validation_and_lattice_history_remain_usable(client, legacy):
    _, data, old_validation, old_result, _ = legacy
    detail = client.get("/api/datasets/legacy").json()
    tables = client.get("/api/datasets/legacy/tables").json()
    graph = client.get("/api/datasets/legacy/graph").json()
    before = client.get("/api/datasets/legacy/history").json()
    assert before["latest"] == old_validation
    assert before["results"] == [old_result]
    assert client.get("/api/datasets/legacy/lattices").json() == old_result
    response = client.post("/api/datasets/legacy/validations")
    assert response.status_code == 201
    checked = response.json()
    assert checked["passed"] is True
    assert checked["incomplete"] == []
    assert checked["version"] == old_validation["version"]
    history = client.get("/api/datasets/legacy/history").json()
    assert history["latest"] == checked
    assert {item["id"] for item in history["history"]} == {"oldcheck", checked["id"]}
    assert old_validation in history["history"]
    assert history["results"] == [old_result]
    assert client.get("/api/datasets/legacy/lattices").json() == old_result
    saved = client.get(f"/api/datasets/legacy/versions/{checked['version']}").json()
    assert saved["turtle"].encode("utf-8") == data
    assert client.get("/api/datasets/legacy").json() == detail
    assert client.get("/api/datasets/legacy/tables").json() == tables
    reloaded_graph = client.get("/api/datasets/legacy/graph").json()
    assert reloaded_graph["nodes"] == graph["nodes"]
    assert sorted(reloaded_graph["edges"], key=str) == sorted(graph["edges"], key=str)
