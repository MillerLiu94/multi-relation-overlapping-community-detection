import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor

from fastapi.testclient import TestClient
import pytest

from app.datasets.store import DatasetStore
from app.http import routes
from app.main import app
from app.ontology import inference_jobs, standard_rdfs
from app.validation.history import snapshot


EX = "https://example.org/national-science/"
RAW = f"@prefix ex: <{EX}> . ex:A ex:enrolledIn ex:Course ."


class DeferredExecutor:
    def submit(self, callback, *args):
        self.callback, self.args = callback, args
        self.future = Future()
        return self.future

    def run(self):
        if self.future.set_running_or_notify_cancel():
            self.callback(*self.args)


def prepare(monkeypatch, tmp_path):
    store = DatasetStore(tmp_path)
    monkeypatch.setattr(routes, "store", store)
    (tmp_path / "study.json").write_text('{"id":"study"}', encoding="utf-8")
    raw_path = tmp_path / "study.ttl"
    raw_path.write_text(RAW, encoding="utf-8")
    version, _, _ = snapshot(store, "study")
    schema, _ = next(standard_rdfs.schemas())
    inputs = {"data_version": version, "schema_id": schema["id"],
              "schema_version": schema["version"]}
    return store, raw_path, inputs


def wait_terminal(client, url, job_id):
    for _ in range(200):
        response = client.get(f"{url}/{job_id}")
        if response.json()["status"] not in ("waiting", "running"):
            return response.json()
        time.sleep(0.01)
    raise AssertionError("推論工作未結束")


def test_waiting_job_can_be_cancelled_repeatedly_without_result(monkeypatch, tmp_path):
    store, raw_path, inputs = prepare(monkeypatch, tmp_path)
    executor = DeferredExecutor()
    monkeypatch.setattr(inference_jobs, "_executor", executor)
    url = "/api/datasets/study/inference-jobs"
    with TestClient(app) as client:
        job_id = client.post(url, json=inputs).json()["id"]
        first = client.post(f"{url}/{job_id}/cancel").json()
        second = client.post(f"{url}/{job_id}/cancel").json()
        assert first["status"] == second["status"] == "cancelled"
        assert first["finished_at"] == second["finished_at"]
        assert "data_version" not in client.get(f"{url}/{job_id}").json()
        assert client.get(f"{url}/{job_id}/result").status_code == 409
        assert not (store.directory / first.get("result_location", "missing")).exists()
        assert raw_path.read_text(encoding="utf-8") == RAW
        assert executor.future.cancelled()


def test_running_job_cancel_races_completion_with_consistent_visibility(monkeypatch, tmp_path):
    store, raw_path, inputs = prepare(monkeypatch, tmp_path)
    executor = ThreadPoolExecutor(max_workers=1)
    monkeypatch.setattr(inference_jobs, "_executor", executor)
    started, release, race = threading.Event(), threading.Event(), threading.Barrier(3)

    def slow_infer(raw, schema, base_iri, whitelist, cancel_event=None):
        started.set()
        assert release.wait(5)
        return {"statistics": {}, "raw_turtle": raw.decode(), "schema_turtle": schema.decode(),
                "validation": {}, "stages": {}}

    monkeypatch.setattr(standard_rdfs, "infer", slow_infer)
    url = "/api/datasets/study/inference-jobs"
    try:
        with TestClient(app) as client:
            job_id = client.post(url, json=inputs).json()["id"]
            assert started.wait(5)
            responses = []
            cancel = threading.Thread(target=lambda: (race.wait(), responses.append(
                client.post(f"{url}/{job_id}/cancel").json())))
            finish = threading.Thread(target=lambda: (race.wait(), release.set()))
            cancel.start()
            finish.start()
            race.wait()
            cancel.join(5)
            finish.join(5)
            job = wait_terminal(client, url, job_id)
            assert job["status"] in ("cancelled", "completed")
            repeated = client.post(f"{url}/{job_id}/cancel").json()
            assert repeated["status"] == job["status"]
            result = client.get(f"{url}/{job_id}/result")
            assert result.status_code == (200 if job["status"] == "completed" else 409)
            if job["status"] == "cancelled":
                assert "data_version" not in client.get(f"{url}/{job_id}").json()
            assert raw_path.read_text(encoding="utf-8") == RAW
    finally:
        release.set()
        executor.shutdown(wait=True)


def test_failed_job_hides_result_and_exact_inputs(monkeypatch, tmp_path):
    store, raw_path, inputs = prepare(monkeypatch, tmp_path)
    executor = ThreadPoolExecutor(max_workers=1)
    monkeypatch.setattr(inference_jobs, "_executor", executor)

    def fail(*args, **kwargs):
        raise RuntimeError("controlled inference failure")

    monkeypatch.setattr(standard_rdfs, "infer", fail)
    url = "/api/datasets/study/inference-jobs"
    try:
        with TestClient(app) as client:
            job_id = client.post(url, json=inputs).json()["id"]
            job = wait_terminal(client, url, job_id)
            assert job["status"] == "failed"
            assert "data_version" not in job
            assert client.get(f"{url}/{job_id}/result").status_code == 409
            assert not (store.directory / "inference-jobs/study" / job_id / "result.json").exists()
            assert raw_path.read_text(encoding="utf-8") == RAW
    finally:
        executor.shutdown(wait=True)


def test_rdfs_closure_stops_when_cancellation_is_requested(monkeypatch):
    cancellation = threading.Event()

    def request_during_validation(graph):
        cancellation.set()
        return []

    monkeypatch.setattr(standard_rdfs, "validate", request_during_validation)
    with pytest.raises(standard_rdfs.InferenceCancelled):
        standard_rdfs.infer(RAW.encode(), next(standard_rdfs.schemas())[1], EX,
                            cancel_event=cancellation)


def test_custom_job_cancellation_during_second_closure_hides_partial_result(monkeypatch, tmp_path):
    store, raw_path, inputs = prepare(monkeypatch, tmp_path)
    executor = DeferredExecutor()
    monkeypatch.setattr(inference_jobs, "_executor", executor)
    expand, calls = standard_rdfs.expand, 0

    def cancel_second_stage(graph, cancel_event=None):
        nonlocal calls
        calls += 1
        if calls == 2:
            cancel_event.set()
        return expand(graph, cancel_event)

    monkeypatch.setattr(standard_rdfs, "expand", cancel_second_stage)
    url = "/api/datasets/study/inference-jobs"
    with TestClient(app) as client:
        response = client.post(url, json={**inputs, "mode": "rdfs-with-custom-rules"})
        job_id = response.json()["id"]
        executor.run()
        job = client.get(f"{url}/{job_id}").json()
        assert job["status"] == "cancelled"
        assert "data_version" not in job
        assert client.get(f"{url}/{job_id}/result").status_code == 409
        assert not (store.directory / "inference-jobs/study" / job_id / "result.json").exists()
        assert raw_path.read_text(encoding="utf-8") == RAW
