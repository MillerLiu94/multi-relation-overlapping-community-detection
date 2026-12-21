"""Run standard inference off-request and publish completed results atomically."""
import re
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Event
from urllib.parse import quote
from uuid import uuid4

from ..errors import ConflictError, NotFoundError
from . import custom, standard
from .job_execution import execute_job
from .job_records import finish_record, now, public_record, read_record, write_record
from .job_runtime import InferenceRuntime
from .replay import replay_completed

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="standard-rdfs")
_runtime = InferenceRuntime()


def _jobs(store, dataset_id):
    if not dataset_id.isalnum():
        raise NotFoundError("找不到指定的資料集。")
    return store.collection("inference-jobs", dataset_id)


def _job(store, dataset_id, job_id):
    if not re.fullmatch(r"[a-f0-9]{32}", job_id):
        raise NotFoundError("找不到指定的推論工作。")
    return _jobs(store, dataset_id).child(job_id)


def submit(store, dataset_id, data_version, schema_id, schema_version, mode="standard-rdfs",
           replay=None, source_result=None):
    if mode not in ("standard-rdfs", "rdfs-with-custom-rules"):
        raise ValueError("不支援的推論模式。")
    jobs = _jobs(store, dataset_id)
    raw = store.read_snapshot(dataset_id, data_version)
    schema, turtle = standard.schema_for(schema_id, schema_version)
    if replay and schema != replay.get("schema"):
        raise ValueError(f"缺少相符的 Schema 版本 {schema_id}/{schema_version}。")
    job_id = uuid4().hex
    collection = jobs.child(job_id)
    replay = replay or {}
    job = {
        "id": job_id, "dataset_id": dataset_id, "data_version": data_version,
        "schema_id": schema_id, "schema_version": schema_version, "schema": schema,
        "data_base_iri": replay.get(
            "data_base_iri", f"https://example.org/national-science/datasets/{quote(dataset_id)}/"),
        "mode": mode,
        "rule_version": replay.get("rule_version", custom.LATEST_RULE_VERSION
                                    if mode == "rdfs-with-custom-rules" else None),
        "engine": deepcopy(replay.get("engine", standard.ENGINE)),
        "whitelist": deepcopy(replay.get("whitelist", standard.WHITELIST)),
        "replay_of": replay.get("replay_of"), "replay_comparison": None,
        "status": "waiting",
        "created_at": now(), "started_at": None, "finished_at": None,
        "statistics": None, "result_location": None, "cancellation_requested": False,
    }
    key = (dataset_id, job_id)
    cancellation = Event()
    with _runtime.lock:
        _runtime.active.add(key)
        _runtime.cancellations[key] = cancellation
    try:
        write_record(collection, "job.json", job)
        future = _executor.submit(execute_job, _runtime, collection, job, raw, turtle,
                                  cancellation, source_result)
        with _runtime.lock:
            if read_record(collection, "job.json")["status"] in ("waiting", "running"):
                _runtime.futures[key] = future
    except Exception:
        _runtime.cleanup(key)
        raise
    return public_record(job)


def recover_interrupted(store):
    """Close abandoned work when the single-process backend restarts."""
    root = store.collection("inference-jobs")
    for dataset_collection in root.children():
        for collection in dataset_collection.children():
            if not collection.exists("job.json"):
                continue
            with _runtime.lock:
                job = read_record(collection)
                key = (job.get("dataset_id"), job.get("id"))
                if key in _runtime.active:
                    continue
                if job["status"] in ("waiting", "running"):
                    status = "cancelled" if job.get("cancellation_requested") else "failed"
                    reason = ("使用者取消推論工作。" if status == "cancelled" else
                              "後端重新啟動，推論已中斷。")
                    finish_record(collection, status, reason)


def list_jobs(store, dataset_id):
    jobs = []
    for collection in _jobs(store, dataset_id).children():
        if collection.exists("job.json"):
            with _runtime.lock:
                jobs.append(read_record(collection))
    return [public_record(job) for job in
            sorted(jobs, key=lambda job: job["created_at"], reverse=True)]


def read_job(store, dataset_id, job_id):
    with _runtime.lock:
        return public_record(read_record(_job(store, dataset_id, job_id)))


def cancel(store, dataset_id, job_id):
    collection = _job(store, dataset_id, job_id)
    key = (dataset_id, job_id)
    with _runtime.lock:
        job = read_record(collection)
        if job["status"] not in ("waiting", "running"):
            return public_record(job)
        cancellation = _runtime.cancellations.get(key)
        if cancellation:
            cancellation.set()
        future = _runtime.futures.get(key)
        if future and future.cancel():
            job = finish_record(collection, "cancelled", "使用者取消推論工作。")
            _runtime.cleanup(key)
        elif not job.get("cancellation_requested"):
            job = {**job, "cancellation_requested": True, "reason": "正在取消推論工作。"}
            write_record(collection, "job.json", job)
        return public_record(job)


def read_result(store, dataset_id, job_id):
    job = read_job(store, dataset_id, job_id)
    if job["status"] != "completed":
        raise ConflictError("工作完成後才能查詢結果。")
    prefix, name = job["result_location"].rsplit("/", 1)
    try:
        result = store.collection(*prefix.split("/")).read_json(name)
    except FileNotFoundError as error:
        raise NotFoundError("找不到指定的推論結果。") from error
    keys = ("raw_turtle", "schema_turtle", "validation", "statistics", "stages")
    if "rule_relationships" in result:
        keys += ("rule_relationships",)
    response = {key: result[key] for key in keys}
    if "comparison" in result:
        response["comparison"] = result["comparison"]
    if "replay_comparison" in result:
        response["replay_comparison"] = result["replay_comparison"]
    return response


def replay(store, dataset_id, job_id):
    return replay_completed(store, dataset_id, job_id)
