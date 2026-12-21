from fastapi.testclient import TestClient

from app.main import create_app
from app.inference import jobs
from app.inference.job_records import PRIVATE_FIELDS
from app.ontology import custom_rules_v2
from tests.test_inference_cancellation import DeferredExecutor, RAW, prepare, wait_terminal


def _submit(monkeypatch, tmp_path):
    store, raw_path, inputs = prepare(monkeypatch, tmp_path)
    executor = DeferredExecutor()
    monkeypatch.setattr(jobs, "_executor", executor)
    client = TestClient(create_app(store))
    response = client.post("/api/datasets/study/inference-jobs", json={
        **inputs, "mode": "rdfs-with-custom-rules"})
    job = response.json()
    assert job["status"] == "waiting"
    assert PRIVATE_FIELDS.isdisjoint(job)
    return client, store, raw_path, executor, job


def test_custom_rule_cancellation_does_not_publish_partial_results(monkeypatch, tmp_path):
    client, store, raw_path, executor, job = _submit(monkeypatch, tmp_path)
    job_path = tmp_path / "inference-jobs/study" / job["id"]
    cancellation = jobs._runtime.cancellations[("study", job["id"])]
    derive = custom_rules_v2.derive

    def cancel_during_rules(graph):
        result = derive(graph)
        cancellation.set()
        return result

    monkeypatch.setattr(custom_rules_v2, "derive", cancel_during_rules)
    executor.run()
    url = f"/api/datasets/study/inference-jobs/{job['id']}"
    record = wait_terminal(client, url.rsplit("/", 1)[0], job["id"])
    assert record["status"] == "cancelled"
    assert "rule_version" not in record
    assert client.get(f"{url}/result").status_code == 409
    assert not (job_path / "result.json").exists()
    assert raw_path.read_text(encoding="utf-8") == RAW
    client.close()


def test_custom_rule_failure_does_not_publish_partial_results(monkeypatch, tmp_path):
    client, store, raw_path, executor, job = _submit(monkeypatch, tmp_path)

    def fail(_graph):
        raise RuntimeError("controlled custom rule failure")

    monkeypatch.setattr(custom_rules_v2, "derive", fail)
    executor.run()
    url = f"/api/datasets/study/inference-jobs/{job['id']}"
    record = wait_terminal(client, url.rsplit("/", 1)[0], job["id"])
    assert record["status"] == "failed"
    assert "data_version" not in record
    assert "rule_version" not in record
    assert client.get(f"{url}/result").status_code == 409
    assert not (tmp_path / "inference-jobs/study" / job["id"] / "result.json").exists()
    assert raw_path.read_text(encoding="utf-8") == RAW
    client.close()
