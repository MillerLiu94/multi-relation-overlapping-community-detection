"""Run standard inference off-request and publish completed results atomically."""
import json
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Lock
from urllib.parse import quote
from uuid import uuid4

from . import standard_rdfs

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="standard-rdfs")
_logger = logging.getLogger(__name__)
_file_lock = Lock()
_active = set()


def _now():
    return datetime.now(timezone.utc).isoformat()


def _directory(store, dataset_id):
    if not dataset_id.isalnum():
        raise FileNotFoundError(dataset_id)
    return store.directory / "inference-jobs" / dataset_id


def _read(path):
    with _file_lock:
        return json.loads(path.read_text(encoding="utf-8"))


def _write(path, record):
    temporary = path.with_suffix(".tmp")
    try:
        temporary.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        with _file_lock:
            os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def submit(store, dataset_id, data_version, schema_id, schema_version):
    directory = _directory(store, dataset_id)
    raw = store.read_snapshot(dataset_id, data_version)
    schema, turtle = standard_rdfs.schema_for(schema_id, schema_version)
    job_id = uuid4().hex
    job_directory = directory / job_id
    job_directory.mkdir(parents=True)
    job = {
        "id": job_id, "dataset_id": dataset_id, "data_version": data_version,
        "schema_id": schema_id, "schema_version": schema_version, "schema": schema,
        "data_base_iri": f"https://example.org/national-science/datasets/{quote(dataset_id)}/",
        "mode": "standard-rdfs", "rule_version": None, "engine": standard_rdfs.ENGINE,
        "whitelist": standard_rdfs.WHITELIST, "status": "waiting",
        "created_at": _now(), "started_at": None, "finished_at": None,
        "statistics": None, "result_location": None,
    }
    with _file_lock:
        _active.add(job_directory.resolve())
    try:
        _write(job_directory / "job.json", job)
        _executor.submit(_execute, job_directory, job, raw, turtle)
    except Exception:
        with _file_lock:
            _active.discard(job_directory.resolve())
        raise
    return job


def _execute(directory, job, raw, schema):
    status_path = directory / "job.json"
    running = {**job, "status": "running", "started_at": _now()}
    try:
        _write(status_path, running)
        result = standard_rdfs.infer(raw, schema, job["data_base_iri"], job["whitelist"])
        _write(directory / "result.json", result)
        location = f'inference-jobs/{job["dataset_id"]}/{job["id"]}/result.json'
        _write(status_path, {**running, "status": "completed", "finished_at": _now(),
                             "statistics": result["statistics"], "result_location": location})
    except Exception:
        _logger.exception("Standard RDFS job %s failed", job["id"])
        _write(status_path, {**running, "status": "failed", "finished_at": _now(),
                             "reason": "無法讀取 RDF 或完成標準 RDFS 推論。"})
    finally:
        with _file_lock:
            _active.discard(directory.resolve())


def recover_interrupted(store):
    """Close abandoned work when the single-process backend restarts."""
    for path in (store.directory / "inference-jobs").glob("*/*/job.json"):
        with _file_lock:
            if path.parent.resolve() in _active:
                continue
        job = _read(path)
        if job["status"] in ("waiting", "running"):
            _write(path, {**job, "status": "failed", "finished_at": _now(),
                          "reason": "後端重新啟動，推論已中斷。"})


def list_jobs(store, dataset_id):
    jobs = map(_read, _directory(store, dataset_id).glob("*/job.json"))
    return sorted(jobs, key=lambda job: job["created_at"], reverse=True)


def read_job(store, dataset_id, job_id):
    if not re.fullmatch(r"[a-f0-9]{32}", job_id):
        raise FileNotFoundError(job_id)
    return _read(_directory(store, dataset_id) / job_id / "job.json")


def read_result(store, dataset_id, job_id):
    job = read_job(store, dataset_id, job_id)
    if job["status"] != "completed":
        raise ValueError("工作完成後才能查詢結果。")
    result = _read(store.directory / job["result_location"])
    return {key: result[key] for key in
            ("raw_turtle", "schema_turtle", "validation", "statistics", "stages")}
