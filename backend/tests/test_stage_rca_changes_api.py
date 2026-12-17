"""HTTP contracts for stage-by-stage RCA changes and pair interpretation transitions."""
import json

from fastapi.testclient import TestClient
from rdflib import Graph, Literal, Namespace, RDF, URIRef

from app.datasets.store import DatasetStore
from app.generation.vocabulary import AIISO, EX, FOAF
from app.http import routes
from app.main import app
from app.relationship_analysis.stage_rca_changes import compare_stage_products
from tests.test_inference_replay import wait_for_job

NS = Namespace("https://example.org/stage-changes/")
FRIEND = URIRef("http://purl.org/vocab/relationship/friendOf")
STAGES = ("S0", "S1", "S2")
KINDS = ("R1", "R2", "R3", "R4")


def _prepare(monkeypatch, tmp_path):
    graph = Graph()
    for name in "PQRS":
        graph.add((NS[name], RDF.type, FOAF.Person))
        graph.add((NS[name], FOAF.name, Literal(name)))
    interest = EX["value/人工智慧"]
    for name in "PQR":
        graph.add((NS[name], FOAF.topic_interest, interest))
    graph.add((NS.Course1, RDF.type, AIISO.Course))
    graph.add((NS.Course1, FOAF.name, Literal("Course1")))
    graph.add((NS.Group1, RDF.type, FOAF.Group))
    graph.add((NS.Group1, FOAF.name, Literal("Group1")))
    for first, second in ("PR", "QR", "SP"):
        graph.add((NS[first], FRIEND, NS[second]))
    (tmp_path / "study.json").write_text(json.dumps({
        "id": "study",
        "generation_status": {"friends": "generated", "blood": "generated"},
    }), encoding="utf-8")
    graph.serialize(destination=tmp_path / "study.ttl", format="turtle")
    monkeypatch.setattr(routes, "store", DatasetStore(tmp_path))
    client = TestClient(app)
    validation = client.post("/api/datasets/study/validations").json()
    assert validation["passed"], validation
    schema = client.get("/api/inference-schemas").json()[0]
    jobs = "/api/datasets/study/inference-jobs"
    submitted = client.post(jobs, json={
        "data_version": validation["version"], "schema_id": schema["id"],
        "schema_version": schema["version"], "mode": "rdfs-with-custom-rules",
    })
    assert submitted.status_code == 202, submitted.text
    job_url = f"{jobs}/{submitted.json()['id']}"
    assert wait_for_job(client, job_url)["status"] == "completed"
    return client, tmp_path, job_url


def _add_fact(client, directory, job_url, stage, triple, source):
    job = client.get(job_url).json()
    path = directory / job["result_location"]
    result = json.loads(path.read_text(encoding="utf-8"))
    row = {"triple": [term.n3() for term in triple], "source": source}
    result["stages"][stage]["facts"].append(row)
    result["stages"][stage]["triples"].append(row)
    path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")


def _comparison(client, job_url):
    response = client.get(f"{job_url}/stage-community-comparison",
                          params=[("stage", stage) for stage in STAGES])
    assert response.status_code == 200, response.text
    return response.json()


def _change(result, previous, current):
    return next(row for row in result["changes"]
                if (row["from_stage"], row["to_stage"]) == (previous, current))


def test_unknown_to_not_established_transition_keeps_other_products_unchanged(
        monkeypatch, tmp_path):
    client, directory, job_url = _prepare(monkeypatch, tmp_path)
    _add_fact(client, directory, job_url, "S0", (NS.Course1, FRIEND, NS.P), "raw")
    result = _comparison(client, job_url)
    assert result["stages"][1]["rca"]["candidates"]
    change = _change(result, "S0", "S1")
    assert change["recomputed_concepts"]["status"] == "unchanged"
    assert change["candidate_members"]["status"] == "unchanged"
    assert change["supporting_pairs"]["status"] == "unchanged"
    assert change["pair_interpretations"]["status"] == "changed"
    transition = next(row for row in change["pair_interpretations"]["transitions"]
                      if row["people"] == [str(NS.P), str(NS.Q)] and row["type"] == "R3")
    assert transition["previous_status"] == "unknown"
    assert transition["current_status"] == "not_established"
    later = _change(result, "S1", "S2")
    assert all(later[key]["status"] == "unchanged" for key in (
        "recomputed_concepts", "candidate_members", "supporting_pairs",
        "pair_interpretations"))


def test_added_supporting_pair_lists_attributes_and_previous_interpretation(
        monkeypatch, tmp_path):
    client, directory, job_url = _prepare(monkeypatch, tmp_path)
    _add_fact(client, directory, job_url, "S2", (NS.S, FRIEND, NS.Q), "custom-rules")
    result = _comparison(client, job_url)
    assert result["stages"][1]["rca"]["candidates"]
    change = _change(result, "S1", "S2")
    assert change["recomputed_concepts"]["status"] == "unchanged"
    assert change["candidate_members"]["status"] == "unchanged"
    assert change["supporting_pairs"]["status"] == "changed"
    assert change["supporting_pairs"]["removed"] == []
    added = next(row for row in change["supporting_pairs"]["added"]
                 if row["people"] == [str(NS.Q), str(NS.S)] and row["type"] == "R3")
    assert added["relation_attributes"]
    assert all(attribute["type"] == "R3" for attribute in added["attributes"])
    previous_attributes = {row["id"]: row for row in
                           result["stages"][1]["rca"]["relation_attributes"]}
    assert all(any(set(pair) == {str(NS.S), str(NS.P)} for pair in
                   previous_attributes[identifier]["supporting_pairs"])
               for identifier in added["relation_attributes"])
    assert added["previous_status"] == "not_established"
    assert added["previous_interpretation"]["status"] == "not_established"
    assert change["pair_interpretations"]["status"] == "changed"
    transition = next(row for row in change["pair_interpretations"]["transitions"]
                      if row["people"] == [str(NS.Q), str(NS.S)] and row["type"] == "R3")
    assert transition["previous_status"] == "not_established"
    assert transition["current_status"] == "established"
    assert _change(result, "S0", "S1")["pair_interpretations"]["status"] == "unchanged"


def _pair_row(people, status):
    return {"people": list(people), "relationships": {
        kind: {"status": status if kind == "R3" else "not_established",
               "reason": None, "coverage_status": "complete",
               "fact_status": "not_acquired"} for kind in KINDS}}


def test_missing_artifact_input_marks_only_that_product_not_comparable():
    people = [str(NS.P), str(NS.Q)]
    before = {"stage": "S0", "pair_results": [_pair_row(people, "unknown")]}
    after = {"stage": "S1", "pair_results": [_pair_row(people, "not_established")]}
    change = compare_stage_products(before, after)
    for key in ("recomputed_concepts", "candidate_members", "supporting_pairs"):
        assert change[key]["status"] == "not_comparable"
        assert change[key]["reason"]
    assert change["pair_interpretations"]["status"] == "changed"
    assert change["pair_interpretations"]["transitions"][0]["previous_status"] == "unknown"
    concept = {"id": "c1", "objects": sorted(people), "attributes": ["a1"]}
    rca = {"scaled_concepts": [concept], "candidates": [{"people": sorted(people)}]}
    before = {"stage": "S0", "rca": {**rca, "relation_attributes": []},
              "pair_results": [_pair_row(people, "not_established")]}
    after = {"stage": "S1", "rca": rca,
             "pair_results": [_pair_row(people, "not_established")]}
    change = compare_stage_products(before, after)
    assert change["recomputed_concepts"]["status"] == "unchanged"
    assert change["candidate_members"]["status"] == "unchanged"
    assert change["supporting_pairs"]["status"] == "not_comparable"
    assert change["pair_interpretations"]["status"] == "unchanged"
    empty = {"stage": "S0", "rca": {"scaled_concepts": [], "candidates": [],
                                    "relation_attributes": []}, "pair_results": []}
    change = compare_stage_products(empty, {**empty, "stage": "S1"})
    assert change["recomputed_concepts"]["status"] == "not_comparable"
    assert change["supporting_pairs"]["status"] == "not_comparable"
    assert change["pair_interpretations"]["status"] == "not_comparable"
