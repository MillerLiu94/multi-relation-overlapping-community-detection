import json
import time

from fastapi.testclient import TestClient
import pytest

from app.datasets.store import DatasetStore
from app.http import routes
from app.main import app
from app.ontology import inference_jobs, standard_rdfs
from app.validation.history import snapshot

EX = "https://example.org/national-science/"
FOAF = "http://xmlns.com/foaf/0.1/"
REL = "http://purl.org/vocab/relationship/"
TYPE = "<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>"
RAW = f"""@prefix ex: <{EX}> .
@prefix foaf: <{FOAF}> .
@prefix rel: <{REL}> .
ex:A ex:enrolledIn ex:Course1 ; ex:teachesCourse ex:Course1 ;
    ex:biologicalSiblingOf ex:B .
ex:B a ex:Student ; ex:enrolledIn ex:Course1 .
ex:T ex:teachesCourse ex:Course1 ; ex:biologicalParentOf ex:B ;
    rel:friendOf ex:A .
ex:Club a foaf:Group ; foaf:member ex:A, ex:B .
"""


def prepare(monkeypatch, tmp_path):
    store = DatasetStore(tmp_path)
    monkeypatch.setattr(routes, "store", store)
    (tmp_path / "study.json").write_text('{"id":"study"}', encoding="utf-8")
    (tmp_path / "study.ttl").write_bytes(RAW.encode())
    version, _, _ = snapshot(store, "study")
    client = TestClient(app)
    schema, = client.get("/api/inference-schemas").json()
    inputs = dict(data_version=version, schema_id=schema["id"], schema_version=schema["version"])
    return client, inputs


def test_standard_job_pins_inputs_and_preserves_raw_findings(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    current = tmp_path / "study.ttl"
    current.write_bytes(b"# newer data")
    jobs = "/api/datasets/study/inference-jobs"
    response = client.post(jobs, json=inputs)
    assert response.status_code == 202
    assert response.json()["status"] == "waiting"
    url = f'{jobs}/{response.json()["id"]}'
    for _ in range(200):
        job = client.get(url).json()
        if job["status"] not in ("waiting", "running"):
            break
        time.sleep(0.025)
    assert job["status"] == "completed", job
    assert all(job[key] == value for key, value in inputs.items())
    assert job["mode"] == "standard-rdfs" and job["rule_version"] is None
    assert job["started_at"] <= job["finished_at"]
    assert job["schema"]["external_axioms"][0]["axiom"] == "rel:friendOf rdfs:subPropertyOf foaf:knows"
    assert job["schema"]["vocabulary"]["ex:biologicalSiblingOf"] == "親兄弟姊妹"
    assert client.get(jobs).json() == [job]

    # Reopen without access to the original dataset store entry.
    assert current.read_bytes() == b"# newer data"
    current.unlink()
    (tmp_path / "study.json").unlink()
    with TestClient(app) as reopened:
        result = reopened.get(f"{url}/result").json()
    assert result["raw_turtle"] == RAW
    assert any(issue["code"] == "relation_role" and issue["source"] == EX + "A"
               and issue["required_role"] == EX + "Student" for issue in result["validation"]["issues"])
    added = {tuple(row["triple"]) for row in result["stages"]["S1"]["facts"]
             if row["source"] == "standard-rdfs"}
    expected_types = [
        ("A", EX + "Student"), ("A", EX + "Teacher"), ("A", FOAF + "Person"),
        ("B", FOAF + "Person"), ("T", EX + "Teacher"), ("T", FOAF + "Person"),
        ("Course1", "http://purl.org/vocab/aiiso/schema#Course"),
    ]
    assert {(f"<{EX}{person}>", TYPE, f"<{kind}>") for person, kind in expected_types} <= added
    for source in ("A", "T"):
        for predicate in ("bloodRelatedTo", "biologicalKinshipWith", "personRelation"):
            assert (f"<{EX}{source}>", f"<{EX}{predicate}>", f"<{EX}B>") in added
    assert (f"<{EX}T>", f"<{FOAF}knows>", f"<{EX}A>") in added
    facts = result["stages"]["S1"]["facts"]
    assert not {row["triple"][1] for row in facts} & {
        f"<{EX}sharedCourseWith>", f"<{EX}sharedCommunityWith>",
    }
    assert [(f"<{EX}T>", f"<{REL}friendOf>", f"<{EX}A>")] == [
        tuple(row["triple"]) for row in facts if row["triple"][1] == f"<{REL}friendOf>"
    ]
    assert (f"<{EX}B>", f"<{EX}biologicalSiblingOf>", f"<{EX}A>") not in added
    assert job["statistics"]["S1"]["domain_added"] == len(added)
    assert all(row["source"] == "raw" for row in result["stages"]["S0"]["facts"])

    closure = result["stages"]["S1"]["triples"]
    sources = {tuple(row["triple"]): row["source"] for row in closure}
    assert len(closure) == job["statistics"]["S1"]["closure_triples"]
    assert len(sources) == len(closure)
    assert len(result["stages"]["S0"]["triples"]) == job["statistics"]["S0"]["raw_triples"]
    inferred = [row for row in closure if row["source"] == "standard-rdfs"]
    assert len(inferred) == job["statistics"]["S1"]["inferred_triples"]
    hierarchy = (f"<{EX}biologicalSiblingOf>",
                 "<http://www.w3.org/2000/01/rdf-schema#subPropertyOf>",
                 f"<{EX}biologicalKinshipWith>")
    assert sources[hierarchy] == "standard-rdfs"
    whitelist = job["whitelist"]
    domain_added = [row for row in inferred if
                    (row["triple"][1] == TYPE and row["triple"][2].strip("<>")
                     in whitelist["rdf_types"]) or
                    (row["triple"][1] != TYPE and row["triple"][1].strip("<>")
                     in whitelist["predicates"])]
    assert len(domain_added) == job["statistics"]["S1"]["domain_added"]
    assert len(inferred) > len(domain_added)


def test_standard_job_requires_exact_versions(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    url = "/api/datasets/study/inference-jobs"
    assert client.post(url, json={**inputs, "data_version": "0" * 64}).status_code == 404
    assert client.post(url, json={**inputs, "schema_version": "unknown"}).status_code == 404
    assert client.get(url).json() == []


def test_custom_mode_pins_rule_version_and_returns_all_stages(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    url = "/api/datasets/study/inference-jobs"
    assert client.post(url, json={**inputs, "mode": "unknown"}).status_code == 422
    response = client.post(url, json={**inputs, "mode": "rdfs-with-custom-rules"})
    assert response.status_code == 202
    job_id = response.json()["id"]
    job_url = f"{url}/{job_id}"
    for _ in range(200):
        job = client.get(job_url).json()
        if job["status"] not in ("waiting", "running"):
            break
        time.sleep(0.025)
    assert job["status"] == "completed", job
    assert job["mode"] == "rdfs-with-custom-rules"
    assert job["rule_version"] == "shared-participation-v2"
    result = client.get(f"{job_url}/result").json()
    assert set(result["stages"]) == {"S0", "S1", "S2"}
    assert {row["rule"] for row in result["rule_relationships"]} == {"R1", "R2"}


@pytest.mark.parametrize("mode", ["standard-rdfs", "rdfs-with-custom-rules"])
def test_job_uses_its_saved_domain_whitelist(monkeypatch, tmp_path, mode):
    class DeferredExecutor:
        def submit(self, callback, *args):
            self.task = callback, args

        def run(self):
            callback, args = self.task
            callback(*args)

    client, inputs = prepare(monkeypatch, tmp_path)
    saved = {"predicates": [EX + "enrolledIn"], "rdf_types": []}
    executor = DeferredExecutor()
    monkeypatch.setattr(inference_jobs, "_executor", executor)
    monkeypatch.setattr(standard_rdfs, "WHITELIST", saved)
    url = "/api/datasets/study/inference-jobs"
    job = client.post(url, json={**inputs, "mode": mode}).json()
    assert "whitelist" not in job

    monkeypatch.setattr(standard_rdfs, "WHITELIST", {"predicates": [], "rdf_types": []})
    executor.run()
    job_url = f'{url}/{job["id"]}'
    assert client.get(job_url).json()["whitelist"] == saved
    result = client.get(f"{job_url}/result").json()
    assert result["statistics"]["S0"]["domain_facts"] == 2
    for stage in result["comparison"]["stages"].values():
        tables = stage["tables"]
        assert tables["enrollment"]["values"] == [[1], [1]]
        assert not any(any(row) for row in tables["people"]["values"])
        assert tables["person_pairs"]["values"] == []
    assert len(result["stages"]["S1"]["triples"]) > 2


def test_interrupted_job_reports_failure_after_restart(monkeypatch, tmp_path):
    _, inputs = prepare(monkeypatch, tmp_path)
    job_id = "a" * 32
    folder = tmp_path / "inference-jobs" / "study" / job_id
    folder.mkdir(parents=True)
    (folder / "job.json").write_text(json.dumps({
        **inputs, "id": job_id, "dataset_id": "study", "status": "running",
        "result_location": None, "finished_at": None,
    }), encoding="utf-8")
    url = f"/api/datasets/study/inference-jobs/{job_id}"
    with TestClient(app) as restarted:
        record = restarted.get(url).json()
        assert record["status"] == "failed"
        assert record["finished_at"]
        assert restarted.get(f"{url}/result").status_code == 409
