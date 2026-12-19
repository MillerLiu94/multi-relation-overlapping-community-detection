"""Run standard inference off-request and publish completed results atomically."""

import logging
import re
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Event
from urllib.parse import quote
from uuid import uuid4

from . import standard_rdfs
from . import custom_inference, rdf_equivalence
from .inference_job_state import InferenceJobState

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="standard-rdfs")
_logger = logging.getLogger(__name__)
_state = InferenceJobState()


def _directory(store, dataset_id):
    if not dataset_id.isalnum():
        raise FileNotFoundError(dataset_id)
    return store.directory / "inference-jobs" / dataset_id


def submit(
    store,
    dataset_id,
    data_version,
    schema_id,
    schema_version,
    mode="standard-rdfs",
    replay=None,
    source_result=None,
):
    if mode not in ("standard-rdfs", "rdfs-with-custom-rules"):
        raise ValueError("不支援的推論模式。")
    directory = _directory(store, dataset_id)
    raw = store.read_snapshot(dataset_id, data_version)
    schema, turtle = standard_rdfs.schema_for(schema_id, schema_version)
    if replay:
        saved_schema = replay.get("schema")
        if not standard_rdfs.same_inference_schema(schema, saved_schema):
            raise ValueError(f"缺少相符的 Schema 版本 {schema_id}/{schema_version}。")
        schema = deepcopy(saved_schema)
    job_id = uuid4().hex
    job_directory = directory / job_id
    job_directory.mkdir(parents=True)
    replay = replay or {}
    job = {
        "id": job_id,
        "dataset_id": dataset_id,
        "data_version": data_version,
        "schema_id": schema_id,
        "schema_version": schema_version,
        "schema": schema,
        "data_base_iri": replay.get(
            "data_base_iri",
            f"https://example.org/national-science/datasets/{quote(dataset_id)}/",
        ),
        "mode": mode,
        "rule_version": replay.get(
            "rule_version",
            (
                custom_inference.LATEST_RULE_VERSION
                if mode == "rdfs-with-custom-rules"
                else None
            ),
        ),
        "engine": deepcopy(replay.get("engine", standard_rdfs.ENGINE)),
        "whitelist": deepcopy(replay.get("whitelist", standard_rdfs.WHITELIST)),
        "replay_of": replay.get("replay_of"),
        "replay_comparison": None,
        "status": "waiting",
        "created_at": _state.now(),
        "started_at": None,
        "finished_at": None,
        "statistics": None,
        "result_location": None,
        "cancellation_requested": False,
    }
    key = job_directory.resolve()
    cancellation = Event()
    with _state.lock:
        _state.active.add(key)
        _state.cancellations[key] = cancellation
    try:
        _state.write(job_directory / "job.json", job)
        future = _executor.submit(
            _execute, job_directory, job, raw, turtle, cancellation, source_result
        )
        with _state.lock:
            if _state.read(job_directory / "job.json")["status"] in (
                "waiting",
                "running",
            ):
                _state.futures[key] = future
    except Exception:
        _state.cleanup(key)
        raise
    return _state.public(job)


def _execute(directory, job, raw, schema, cancellation, source_result=None):
    status_path = directory / "job.json"
    key = directory.resolve()
    try:
        with _state.lock:
            current = _state.read(status_path)
            if cancellation.is_set() or current.get("cancellation_requested"):
                _state.finish(status_path, "cancelled", "使用者取消推論工作。")
                return
            running = {**current, "status": "running", "started_at": _state.now()}
            _state.write(status_path, running)
        inputs = (raw, schema, job["data_base_iri"], job["whitelist"])
        if job["mode"] == "rdfs-with-custom-rules":
            result = custom_inference.infer(
                *inputs, cancel_event=cancellation, rule_version=job["rule_version"]
            )
        else:
            result = standard_rdfs.infer(*inputs, cancel_event=cancellation)
        if source_result is not None:
            result["replay_comparison"] = rdf_equivalence.compare_results(
                source_result, result, job["replay_of"]
            )
        with _state.lock:
            current = _state.read(status_path)
            if current["status"] not in ("waiting", "running"):
                return
            if cancellation.is_set() or current.get("cancellation_requested"):
                _state.finish(status_path, "cancelled", "使用者取消推論工作。")
                return
            _state.write(directory / "result.json", result)
            location = f'inference-jobs/{job["dataset_id"]}/{job["id"]}/result.json'
            _state.write(
                status_path,
                {
                    **current,
                    "status": "completed",
                    "finished_at": _state.now(),
                    "statistics": result["statistics"],
                    "result_location": location,
                    "replay_comparison": result.get("replay_comparison"),
                    "reason": None,
                    "cancellation_requested": False,
                },
            )
    except standard_rdfs.InferenceCancelled:
        with _state.lock:
            current = _state.read(status_path)
            if current["status"] in ("waiting", "running"):
                _state.finish(status_path, "cancelled", "使用者取消推論工作。")
    except Exception:
        _logger.exception("Standard RDFS job %s failed", job["id"])
        with _state.lock:
            current = _state.read(status_path)
            if current["status"] in ("waiting", "running"):
                status = "cancelled" if cancellation.is_set() else "failed"
                reason = (
                    "使用者取消推論工作。"
                    if status == "cancelled"
                    else "無法讀取 RDF 或完成推論工作。"
                )
                _state.finish(status_path, status, reason)
    finally:
        _state.cleanup(key)


def recover_interrupted(store):
    """Close abandoned work when the single-process backend restarts."""
    for path in (store.directory / "inference-jobs").glob("*/*/job.json"):
        with _state.lock:
            if path.parent.resolve() in _state.active:
                continue
        job = _state.read(path)
        if job["status"] in ("waiting", "running"):
            status = "cancelled" if job.get("cancellation_requested") else "failed"
            reason = (
                "使用者取消推論工作。"
                if status == "cancelled"
                else "後端重新啟動，推論已中斷。"
            )
            with _state.lock:
                _state.finish(path, status, reason)


def list_jobs(store, dataset_id):
    jobs = map(_state.read, _directory(store, dataset_id).glob("*/job.json"))
    return [
        _state.public(job)
        for job in sorted(jobs, key=lambda job: job["created_at"], reverse=True)
    ]


def read_job(store, dataset_id, job_id):
    if not re.fullmatch(r"[a-f0-9]{32}", job_id):
        raise FileNotFoundError(job_id)
    return _state.public(
        _state.read(_directory(store, dataset_id) / job_id / "job.json")
    )


def cancel(store, dataset_id, job_id):
    return _state.cancel(_directory(store, dataset_id), job_id)


def read_result(store, dataset_id, job_id, job=None):
    job = job if job is not None else read_job(store, dataset_id, job_id)
    if job["status"] != "completed":
        raise ValueError("工作完成後才能查詢結果。")
    result = _state.read(store.directory / job["result_location"])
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
    from .inference_replay import replay_completed

    return replay_completed(store, dataset_id, job_id)
