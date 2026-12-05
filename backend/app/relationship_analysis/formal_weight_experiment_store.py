"""Immutable snapshots of formal inference-stage weight experiments."""
import json
import os
import re
from uuid import uuid4

EXPERIMENT_ID = re.compile(r"[a-f0-9]{32}")


def _directory(store, dataset_id, job_id):
    if not dataset_id.isalnum() or not EXPERIMENT_ID.fullmatch(job_id):
        raise FileNotFoundError(job_id)
    return store.directory / "formal-weight-experiments" / dataset_id / job_id


def save_experiment(store, record):
    directory = _directory(store, record["dataset_id"], record["job_id"])
    directory.mkdir(parents=True, exist_ok=True)
    saved = {"id": uuid4().hex, **record}
    path = directory / f"{saved['id']}.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)
    return saved


def list_experiments(store, dataset_id, job_id):
    directory = _directory(store, dataset_id, job_id)
    if not directory.exists():
        return []
    summaries = []
    for path in directory.glob("*.json"):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("dataset_id") != dataset_id or record.get("job_id") != job_id:
            raise ValueError("正式權重實驗紀錄識別不符。")
        summaries.append({key: record[key] for key in ("id", "created_at", "config")})
    return sorted(summaries, key=lambda item: item["created_at"], reverse=True)


def load_experiment(store, dataset_id, job_id, experiment_id):
    if not EXPERIMENT_ID.fullmatch(experiment_id):
        raise FileNotFoundError(experiment_id)
    path = _directory(store, dataset_id, job_id) / f"{experiment_id}.json"
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise FileNotFoundError(experiment_id) from error
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError("正式權重實驗紀錄損毀或無法讀取。") from error
    if (record.get("id") != experiment_id or record.get("dataset_id") != dataset_id
            or record.get("job_id") != job_id):
        raise ValueError("正式權重實驗紀錄識別不符。")
    return record
