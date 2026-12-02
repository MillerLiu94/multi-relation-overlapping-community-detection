import json
from pathlib import Path
from shutil import copyfile

import pytest
from fastapi.testclient import TestClient

from app.http import routes
from app.main import app

BASE = "https://example.org/ae-community/"
A, B, C, D, E = [BASE + person for person in "ABCDE"]
KINDS = ["R1", "R2", "R3", "R4"]
DATASET = "/api/datasets/aecommunity"
ANALYSIS = DATASET + "/relationship-analysis"


@pytest.fixture
def study(monkeypatch, tmp_path):
    fixtures = Path(__file__).parent / "fixtures"
    for name in ("aecommunity.ttl", "aecommunity.json"):
        copyfile(fixtures / name, tmp_path / name)
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    return TestClient(app), tmp_path


def validated_version(client):
    response = client.post(DATASET + "/validations")
    assert response.status_code == 201, response.text
    assert response.json()["passed"], response.json()["issues"]
    return response.json()["version"]


def run(client, **overrides):
    response = client.post(ANALYSIS + "/communities", json={
        "selected_types": KINDS, "threshold": 0.5, "minimum_size": 3, **overrides,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_reproduces_validated_a_e_distances_and_overlapping_maximal_cliques(study):
    client, _ = study
    response = client.get("/api/datasets")
    assert response.status_code == 200, response.text
    assert [dataset["id"] for dataset in response.json()] == ["aecommunity"]
    version = validated_version(client)
    response = client.get(ANALYSIS, params={"data_version": version})
    assert response.status_code == 200, response.text
    analysis = response.json()
    assert analysis["complete"] and analysis["binary_relations"]["pairs"] == {
        "R1": [[A, B], [C, D]], "R2": [[A, B], [B, C], [C, D]],
        "R3": [[A, C], [C, E]], "R4": [[D, E]],
    }

    result = run(client, data_version=version)
    assert result["status"] == "complete"
    assert result["data_version"] == version
    assert result["weight_profile"]["weights"] == {"R1": 1, "R2": 2, "R3": 3, "R4": 5}
    assert result["selected_types"] == KINDS
    assert result["threshold"] == 0.5 and result["minimum_size"] == 3
    assert result["people"] == [A, B, C, D, E]
    third, half, fifth, inf = 1 / 3, 1 / 2, 1 / 5, "infinity"
    assert result["distance_matrix"] == [
        [0, third, third, inf, inf],
        [third, 0, half, inf, inf],
        [third, half, 0, third, third],
        [inf, inf, third, 0, fifth],
        [inf, inf, third, fifth, 0],
    ]
    rows = {tuple(row["people"]): row for row in result["results"]}
    assert rows[A, A]["status"] == "self"
    assert rows[A, D]["status"] == "no_direct_relationship"
    assert rows[B, C]["status"] == "calculated" and rows[B, C]["distance"] == half
    evidence = {(pair, relation["type"]): relation["evidence"]
                for pair, row in rows.items() for relation in row["types"]
                if relation["status"] == "established"}
    assert evidence == {
        (tuple(person["id"] for person in row["people"]), row["type"]): row["evidence"]
        for row in analysis["relationships"]
    }
    assert [evidence[pair, kind][0]["entity"]["id"] for pair, kind in (
        ((A, B), "R1"), ((C, D), "R1"), ((A, B), "R2"), ((B, C), "R2"), ((C, D), "R2"),
    )] == [BASE + name for name in ("courseAB", "courseCD", "clubAB", "clubBC", "clubCD")]
    assert result["retained_edge_count"] == 6
    assert result["communities"] == [[A, B, C], [C, D, E]]
    assert result["overlapping_members"] == [C]


def test_path_has_no_community_and_isolated_uri_stays_in_matrix(study):
    client, directory = study
    with (directory / "aecommunity.ttl").open("a", encoding="utf-8") as rdf:
        rdf.write('\nstudy:F a foaf:Person ; foaf:name "A" .\n')

    result = run(client, data_version=validated_version(client), selected_types=["R3"])
    assert result["status"] == "complete"
    assert result["selected_types"] == ["R3"]
    assert result["people"] == [A, B, C, D, E, BASE + "F"]
    assert result["distance_matrix"][-1] == ["infinity"] * 5 + [0]
    assert result["distance_matrix"][0][-1] == "infinity"
    assert result["retained_edge_count"] == 2  # A–C–E has no A–E edge.
    assert result["communities"] == result["overlapping_members"] == []


@pytest.mark.parametrize("problem, reason", [("coverage", "涵蓋狀態未知"), ("invalid_fact", "資料問題")])
def test_unknown_pairs_keep_evidence_and_require_repair_or_explicit_reselection(study, problem, reason):
    client, directory = study
    source = directory / ("aecommunity.json" if problem == "coverage" else "aecommunity.ttl")
    original = source.read_text(encoding="utf-8")
    if problem == "coverage":
        metadata = json.loads(original)
        metadata["generation_status"]["friends"] = "unknown"
        source.write_text(json.dumps(metadata), encoding="utf-8")
    else:
        source.write_text(original + "\nstudy:B rel:friendOf study:Missing .\n", encoding="utf-8")

    result = run(client)
    assert result["status"] == "insufficient_data"
    assert result["selected_types"] == KINDS
    assert result["retained_edge_count"] is result["communities"] is result["overlapping_members"] is None
    assert {tuple(detail["people"]) for detail in result["missing"]} == {
        (A, B), (A, D), (A, E), (B, C), (B, D), (B, E), (C, D), (D, E),
    }
    assert all(detail["type"] == "R3" and detail["information"] == "pair_interpretation"
               and reason in detail["reason"] for detail in result["missing"])
    rows = {tuple(row["people"]): row for row in result["results"]}
    assert rows[A, B]["status"] == "insufficient_data" and rows[A, B]["distance"] is None
    assert result["distance_matrix"][0][1] is result["distance_matrix"][1][0] is None
    assert [item["status"] for item in rows[A, B]["types"]] == [
        "established", "established", "unknown", "not_established",
    ]
    assert rows[A, C]["status"] == "calculated" and rows[A, C]["distance"] == 1 / 3

    reduced = run(client, selected_types=["R1", "R2", "R4"])
    assert reduced["status"] == "complete" and reduced["missing"] == []
    assert reduced["selected_types"] == ["R1", "R2", "R4"]
    assert reduced["retained_edge_count"] == 4 and reduced["communities"] == []

    source.write_text(original, encoding="utf-8")
    repaired = run(client, data_version=validated_version(client))
    assert repaired["status"] == "complete" and repaired["selected_types"] == KINDS
    assert repaired["communities"] == [[A, B, C], [C, D, E]]


def test_different_sized_maximal_cliques_and_multiple_facts_for_one_type(study):
    client, directory = study
    with (directory / "aecommunity.ttl").open("a", encoding="utf-8") as rdf:
        rdf.write('''
study:F a foaf:Person ; foaf:name "F" ; rel:friendOf study:A, study:B, study:C .
study:E ex:biologicalParentOf study:D .
''')

    version = validated_version(client)
    result = run(client, data_version=version)
    assert result["retained_edge_count"] == 9
    assert result["communities"] == [[A, B, C, BASE + "F"], [C, D, E]]
    assert result["overlapping_members"] == [C]
    blood = next(row for row in result["results"] if row["people"] == [D, E])
    assert blood["distance"] == 1 / 5
    assert len(blood["types"][-1]["evidence"]) == 2

    larger = run(client, data_version=version, minimum_size=4)
    assert larger["communities"] == [[A, B, C, BASE + "F"]]
    assert larger["overlapping_members"] == []


def test_returns_client_error_for_a_threshold_outside_the_finite_range(study):
    client, _ = study
    response = client.post(ANALYSIS + "/communities",
                           content='{"selected_types":["R3"],"threshold":1e999,"minimum_size":3}',
                           headers={"Content-Type": "application/json"})
    assert response.status_code == 422


def test_uses_the_requested_weight_version(study):
    client, _ = study
    response = client.post("/api/relationship-weights", json={
        "weights": {"R1": 1, "R2": 1, "R3": 3, "R4": 5},
    })
    assert response.status_code == 201, response.text
    profile = response.json()
    result = run(client, data_version=validated_version(client), weight_version=profile["id"])
    assert result["weight_profile"] == profile
    assert result["distance_matrix"][1][2] == 1
    assert result["retained_edge_count"] == 5
    assert result["communities"] == [[C, D, E]]
