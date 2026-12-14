import time

import pytest

from app.ontology import custom_inference, standard_rdfs
from app.ontology.rdf_equivalence import compare_results
from tests.test_standard_inference_api import prepare


def wait_for_job(client, url):
    for _ in range(200):
        job = client.get(url).json()
        if job["status"] not in ("waiting", "running"):
            return job
        time.sleep(0.025)
    raise AssertionError("推論工作未在期限內完成")


@pytest.mark.parametrize("mode,stages,rule_version", [
    ("standard-rdfs", {"S0", "S1"}, None),
    ("rdfs-with-custom-rules", {"S0", "S1", "S2"}, "shared-participation-v2"),
    ("rdfs-with-custom-rules", {"S0", "S1", "S2"}, "shared-participation-v1"),
])
def test_completed_job_replays_saved_inputs_and_compares_each_stage(
        monkeypatch, tmp_path, mode, stages, rule_version):
    client, inputs = prepare(monkeypatch, tmp_path)
    path = "/api/datasets/study/inference-jobs"
    with monkeypatch.context() as saved_defaults:
        saved_defaults.setattr(custom_inference, "LATEST_RULE_VERSION", rule_version)
        original = client.post(path, json={**inputs, "mode": mode}).json()
    original_url = f'{path}/{original["id"]}'
    original = wait_for_job(client, original_url)
    original_result = client.get(f"{original_url}/result").json()
    (tmp_path / "study.ttl").write_bytes(b"# current RDF changed after the saved run")
    monkeypatch.setattr(standard_rdfs, "WHITELIST", {"predicates": [], "rdf_types": []})

    response = client.post(f"{original_url}/replay")

    assert response.status_code == 202, response.text
    assert {"schema", "engine", "rule_version", "whitelist"}.isdisjoint(response.json())
    replay = wait_for_job(client, f'{path}/{response.json()["id"]}')
    replay_result = client.get(f'{path}/{replay["id"]}/result').json()
    assert replay["replay_of"] == original["id"]
    assert replay["data_version"] == original["data_version"]
    assert replay["schema"] == original["schema"]
    assert replay["engine"] == original["engine"]
    assert replay["whitelist"] == original["whitelist"]
    assert replay["mode"] == original["mode"]
    assert replay["rule_version"] == original["rule_version"] == rule_version
    assert replay["replay_comparison"] == {
        "source_job_id": original["id"], "equivalent": True,
        "stages": {stage: True for stage in sorted(stages)},
    }
    assert replay_result["replay_comparison"] == replay["replay_comparison"]
    assert replay_result["raw_turtle"] == original_result["raw_turtle"]
    assert client.get(f"{original_url}/result").json() == original_result


def test_replay_reports_unavailable_saved_schema(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    path = "/api/datasets/study/inference-jobs"
    job = client.post(path, json=inputs).json()
    job = wait_for_job(client, f'{path}/{job["id"]}')
    monkeypatch.setattr(standard_rdfs, "schemas", lambda: iter(()))

    response = client.post(f'{path}/{job["id"]}/replay')

    assert response.status_code == 409
    assert f'{job["schema_id"]}/{job["schema_version"]}' in response.json()["detail"]


def test_replay_requires_the_saved_external_axiom_record(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    path = "/api/datasets/study/inference-jobs"
    job = client.post(path, json=inputs).json()
    wait_for_job(client, f'{path}/{job["id"]}')
    metadata, turtle = next(standard_rdfs.schemas())
    monkeypatch.setattr(standard_rdfs, "schemas", lambda: iter((
        ({**metadata, "external_axioms": []}, turtle),)))

    response = client.post(f'{path}/{job["id"]}/replay')

    assert response.status_code == 409
    assert "外部公理版本" in response.json()["detail"]


def test_replay_keeps_the_vocabulary_saved_before_a_label_change(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    path = "/api/datasets/study/inference-jobs"
    metadata, turtle = next(standard_rdfs.schemas())
    saved_vocabulary = {**metadata["vocabulary"], "ex:biologicalSiblingOf": "生物學手足"}
    saved_schema = {**metadata, "vocabulary": saved_vocabulary}
    with monkeypatch.context() as previous_schema:
        previous_schema.setattr(standard_rdfs, "schemas", lambda: iter(((saved_schema, turtle),)))
        original = client.post(path, json=inputs).json()
        original_url = f'{path}/{original["id"]}'
        assert wait_for_job(client, original_url)["status"] == "completed"

    response = client.post(f"{original_url}/replay")

    assert response.status_code == 202, response.text
    replay = wait_for_job(client, f'{path}/{response.json()["id"]}')
    assert replay["schema"] == saved_schema
    assert replay["replay_comparison"]["equivalent"] is True


def test_replay_reports_unavailable_saved_rule_version(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    path = "/api/datasets/study/inference-jobs"
    job = client.post(path, json={**inputs, "mode": "rdfs-with-custom-rules"}).json()
    job = wait_for_job(client, f'{path}/{job["id"]}')
    monkeypatch.delitem(custom_inference.RULES, job["rule_version"])

    response = client.post(f'{path}/{job["id"]}/replay')

    assert response.status_code == 409
    assert job["rule_version"] in response.json()["detail"]


def test_replay_reports_unavailable_saved_data_version(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    path = "/api/datasets/study/inference-jobs"
    job = client.post(path, json=inputs).json()
    wait_for_job(client, f'{path}/{job["id"]}')
    (tmp_path / "versions" / "study" / f'{inputs["data_version"]}.ttl').unlink()

    response = client.post(f'{path}/{job["id"]}/replay')

    assert response.status_code == 409
    assert "study/" + inputs["data_version"] in response.json()["detail"]


def test_replay_reports_unavailable_saved_engine(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    path = "/api/datasets/study/inference-jobs"
    job = client.post(path, json=inputs).json()
    wait_for_job(client, f'{path}/{job["id"]}')
    monkeypatch.setattr(standard_rdfs, "ENGINE", {"name": "missing-engine", "version": "0"})

    response = client.post(f'{path}/{job["id"]}/replay')

    assert response.status_code == 409
    assert "缺少引擎版本" in response.json()["detail"]


def test_graph_comparison_ignores_blank_node_labels_and_triple_order():
    predicate = "<https://example.org/p>"
    subject = "<https://example.org/s>"
    original = {"stages": {"S0": {"triples": [
        {"triple": [subject, predicate, "_:old"]},
        {"triple": ["_:old", predicate, '"value"']},
    ]}}}
    replay = {"stages": {"S0": {"triples": [
        {"triple": ["_:new", predicate, '"value"']},
        {"triple": [subject, predicate, "_:new"]},
    ]}}}

    assert compare_results(original, replay, "source") == {
        "source_job_id": "source", "equivalent": True, "stages": {"S0": True},
    }


def test_graph_comparison_accepts_literal_subjects_in_rdfs_axiomatic_closure():
    triple = ['"value"', "<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>",
              "<http://www.w3.org/2000/01/rdf-schema#Resource>"]
    result = {"stages": {"S1": {"triples": [{"triple": triple}]}}}

    assert compare_results(result, result, "source")["equivalent"] is True
