"""Regression coverage for saved community experiments."""
from pathlib import Path
from shutil import copyfile

import pytest
from fastapi.testclient import TestClient
from rdflib import Graph, Literal, Namespace, RDF, URIRef

from app.formal_contexts.tables import attribute_values
from app.generation.vocabulary import AIISO, EX, FOAF
from app.http import routes
from app.lattices.service import create as create_lattices
from app.main import app


DATASET = "/api/datasets/aecommunity"
EXPERIMENTS = DATASET + "/relationship-analysis/experiments"
PEOPLE = [f"https://example.org/ae-community/{name}" for name in "ABCDE"]
FREQUENCY = {"start_date": "2026-01-01", "end_date": "2026-01-31",
             "observation_coverage": "complete"}


@pytest.fixture
def study(monkeypatch, tmp_path):
    fixture = Path(__file__).parent / "fixtures"
    for name in ("aecommunity.ttl", "aecommunity.json"):
        copyfile(fixture / name, tmp_path / name)
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    with TestClient(app) as client:
        validation = client.post(DATASET + "/validations")
        assert validation.json()["passed"]
        yield client


def _create(client, mode, thresholds, **options):
    response = client.post(EXPERIMENTS, json={"mode": mode, "thresholds": thresholds, **options})
    assert response.status_code == 201, response.text
    return response.json()


def _evaluate(client, run, communities):
    response = client.post(f"{EXPERIMENTS}/{run['id']}/evaluation",
                           json={"expected_communities": communities})
    assert response.status_code == 200, response.text
    return response.json()["results"]


def test_replay_uses_saved_initial_lattice_even_after_rebuilding(study):
    create_lattices(routes.store, "aecommunity")
    original = _create(study, "E5", [.2, .5], **FREQUENCY)
    create_lattices(routes.store, "aecommunity")
    url = f"{EXPERIMENTS}/{original['id']}/replay"
    replay = study.post(url)
    assert replay.status_code == 201, replay.text
    assert replay.json()["rca"] == original["rca"]
    assert replay.json()["results"] == original["results"]
    for lattice in (routes.store.directory / "lattices" / "aecommunity").glob("*.json"):
        lattice.rename(lattice.with_suffix(".bak"))
    replay_without_lattice_file = study.post(url)
    assert replay_without_lattice_file.status_code == 201, replay_without_lattice_file.text
    assert replay_without_lattice_file.json()["rca"] == original["rca"]


def test_evaluation_keeps_threshold_and_relation_identity(study):
    create_lattices(routes.store, "aecommunity")
    e5 = _create(study, "E5", [.2, .5], **FREQUENCY)
    assert [row["threshold"] for row in _evaluate(study, e5, [])] == [.2, .5]
    e1 = _create(study, "E1", [1.0])
    assert [row["experiment_type"] for row in _evaluate(study, e1, [])] == ["R1", "R2", "R3", "R4"]


def test_duplicate_expected_group_is_scored_once(study):
    run = _create(study, "E3", [.5])
    expected = [PEOPLE[:3], PEOPLE[2:]]
    repeated = [*expected, list(reversed(expected[0]))]
    assert _evaluate(study, run, expected) == _evaluate(study, run, repeated)


@pytest.mark.parametrize("mode", ["E1", "E3", "E4", "E5"])
def test_explicit_reduced_types_are_used_and_recorded(study, mode):
    create_lattices(routes.store, "aecommunity")
    run = _create(study, mode, [.5], selected_types=["R3"], **FREQUENCY)
    assert run["config"]["selected_types"] == ["R3"]
    assert run["config"]["scope"] == "narrowed"
    results = run.get("e4_results", run["results"])
    assert [result["selected_types"] for result in results] == [["R3"]]


def test_frequency_weight_overflow_does_not_create_zero_distance(study):
    profile = study.post("/api/relationship-weights", json={
        "weights": dict.fromkeys(("R1", "R2", "R3", "R4"), 1e308),
    })
    assert profile.status_code == 201, profile.text
    run = _create(study, "E4", [0.0], weight_version=profile.json()["id"], **FREQUENCY)
    assert run["results"][0]["distance_matrix"][0][1] == pytest.approx(5e-309, abs=0)
    assert run["results"][0]["retained_edge_count"] == 0


@pytest.mark.parametrize("mode", ["E4", "E5"])
def test_incomplete_observation_does_not_report_empty_overlap(study, mode):
    create_lattices(routes.store, "aecommunity")
    observation = {**FREQUENCY, "observation_coverage": "partial"}
    run = _create(study, mode, [.5], **observation)
    assert run["results"][0]["status"] == "insufficient_data"
    assert run["results"][0]["overlapping_members"] is None


def test_rca_marks_full_population_excluded_even_without_relation_attributes(study):
    people = Namespace("https://example.org/rca-hand-calculation/")
    friend = URIRef("http://purl.org/vocab/relationship/friendOf")
    graph = Graph()
    for name in "PQRST":
        graph.add((people[name], RDF.type, FOAF.Person))
        graph.add((people[name], FOAF.name, Literal(name)))
    graph.add((people["course"], RDF.type, AIISO.Course))
    graph.add((people["club"], RDF.type, FOAF.Group))
    for name in "PQR":
        graph.add((people[name], FOAF.topic_interest, attribute_values("interests")[0]))
    for first, second in ("PQ", "QR", "RS"):
        graph.add((people[first], friend, people[second]))
    graph.add((people["P"], EX.bloodRelatedTo, people["T"]))
    graph.serialize(destination=routes.store.directory / "aecommunity.ttl", format="turtle")
    assert study.post(DATASET + "/validations").json()["passed"]
    create_lattices(routes.store, "aecommunity")
    response = study.post(DATASET + "/relationship-analysis/rca",
                          json={"selected_types": ["R1", "R2", "R3", "R4"]})
    assert response.status_code == 200, response.text
    result = response.json()
    assert [row["people"] for row in result["candidates"]] == [
        [str(people[name]) for name in names] for names in ("PQR", "PQRS")]
    full_population = [str(people[name]) for name in "PQRST"]
    excluded = next(row for row in result["excluded_concepts"] if row["people"] == full_population)
    assert excluded["exclusion_reason"] == "covers_all_people"
    assert excluded["relation_attributes"] == []
