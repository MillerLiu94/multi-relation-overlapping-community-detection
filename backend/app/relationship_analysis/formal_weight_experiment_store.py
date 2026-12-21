"""Immutable snapshots of formal inference-stage weight experiments."""
import json
import re
from uuid import uuid4

from ..errors import ConflictError, NotFoundError

EXPERIMENT_ID = re.compile(r"[a-f0-9]{32}")


def _collection(store, dataset_id, job_id):
    if not dataset_id.isalnum() or not EXPERIMENT_ID.fullmatch(job_id):
        raise NotFoundError("找不到指定的資料集或推論工作。")
    return store.collection("formal-weight-experiments", dataset_id, job_id)


def save_experiment(store, record):
    collection = _collection(store, record["dataset_id"], record["job_id"])
    saved = {"id": uuid4().hex, **record}
    collection.write_json(f"{saved['id']}.json", saved, indent=2)
    return saved


def list_experiments(store, dataset_id, job_id):
    collection = _collection(store, dataset_id, job_id)
    summaries = []
    for name in collection.names("*.json"):
        record = collection.read_json(f"{name}.json")
        if record.get("dataset_id") != dataset_id or record.get("job_id") != job_id:
            raise ConflictError("正式權重實驗紀錄識別不符。")
        summaries.append({key: record[key] for key in ("id", "created_at", "config")})
    return sorted(summaries, key=lambda item: item["created_at"], reverse=True)


def load_experiment(store, dataset_id, job_id, experiment_id):
    if not EXPERIMENT_ID.fullmatch(experiment_id):
        raise NotFoundError("找不到指定的正式權重實驗。")
    collection = _collection(store, dataset_id, job_id)
    try:
        record = collection.read_json(f"{experiment_id}.json")
    except FileNotFoundError as error:
        raise NotFoundError("找不到指定的正式權重實驗。") from error
    except (OSError, json.JSONDecodeError) as error:
        raise ConflictError("正式權重實驗紀錄損毀或無法讀取。") from error
    if (record.get("id") != experiment_id or record.get("dataset_id") != dataset_id
            or record.get("job_id") != job_id):
        raise ConflictError("正式權重實驗紀錄識別不符。")
    return record
