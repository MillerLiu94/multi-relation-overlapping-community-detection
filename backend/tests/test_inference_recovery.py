"""推論工作在中斷重啟後回收的行為測試。"""
from app.datasets.store import DatasetStore
from app.inference import jobs


def _job(job_id, **overrides):
    record = {"id": job_id, "dataset_id": "study", "status": "running",
              "cancellation_requested": False, "created_at": "2026-01-01T00:00:00+00:00",
              "result_location": None, "finished_at": None}
    record.update(overrides)
    return record


def test_recover_interrupted_closes_abandoned_jobs(tmp_path):
    store = DatasetStore(tmp_path)
    failed_id, cancelled_id = "a" * 32, "b" * 32
    failed = store.collection("inference-jobs", "study", failed_id)
    cancelled = store.collection("inference-jobs", "study", cancelled_id)
    failed.write_json("result.json", {"partial": True})
    failed.write_json("job.json", _job(
        failed_id, result_location=f"inference-jobs/study/{failed_id}/result.json"))
    cancelled.write_json("job.json", _job(cancelled_id, cancellation_requested=True))

    jobs.recover_interrupted(store)

    failed_record = failed.read_json("job.json")
    cancelled_record = cancelled.read_json("job.json")
    assert failed_record["status"] == "failed" and failed_record["finished_at"]
    assert failed_record["result_location"] is None
    assert cancelled_record["status"] == "cancelled"
    assert not failed.exists("result.json")


def test_recover_interrupted_skips_active_job(tmp_path):
    store = DatasetStore(tmp_path)
    job_id = "c" * 32
    collection = store.collection("inference-jobs", "study", job_id)
    collection.write_json("job.json", _job(job_id))
    key = ("study", job_id)
    jobs._runtime.active.add(key)
    try:
        jobs.recover_interrupted(store)
        assert collection.read_json("job.json")["status"] == "running"
    finally:
        jobs._runtime.active.discard(key)
