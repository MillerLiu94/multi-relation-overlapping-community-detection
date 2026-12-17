"""Immutable JSON records for reproducible community experiments."""
import json
import os
import re
from uuid import uuid4

RUN_ID = re.compile(r"[a-f0-9]{32}")


def _directory(store, dataset_id):
    if not dataset_id.isalnum():
        raise FileNotFoundError(dataset_id)
    return store.directory / "community-experiments" / dataset_id


def save_run(store, dataset_id, record):
    directory = _directory(store, dataset_id)
    directory.mkdir(parents=True, exist_ok=True)
    record = {"id": uuid4().hex, **record}
    path = directory / f"{record['id']}.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)
    return record


def delete_run(store, dataset_id, run_id):
    if not RUN_ID.fullmatch(run_id):
        return
    path = _directory(store, dataset_id) / f"{run_id}.json"
    path.unlink(missing_ok=True)


def load_run(store, dataset_id, run_id):
    if not RUN_ID.fullmatch(run_id):
        raise FileNotFoundError(run_id)
    path = _directory(store, dataset_id) / f"{run_id}.json"
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise FileNotFoundError(run_id) from error
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError("實驗紀錄損毀或無法讀取，無法重跑。") from error
    if record.get("id") != run_id or record.get("dataset_id") != dataset_id:
        raise ValueError("實驗紀錄識別不符，無法重跑。")
    return record
