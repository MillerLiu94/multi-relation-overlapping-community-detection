"""Persist and retrieve exact raw RDF inputs handed to downstream modules."""
import json
import os
from datetime import datetime, timezone
from uuid import uuid4


def create(store, dataset_id: str, data_version: str, schema_version: str) -> dict:
    store.read_snapshot(dataset_id, data_version)
    if not schema_version.strip():
        raise ValueError("Schema 版本不可為空。")
    record = {
        "id": uuid4().hex,
        "dataset_id": dataset_id,
        "data_version": data_version,
        "schema_version": schema_version.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    directory = store.directory / "handoffs" / dataset_id
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{record['id']}.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, path)
    return record


def list_for_dataset(store, dataset_id: str) -> list[dict]:
    if not dataset_id.isalnum() or not (store.directory / f"{dataset_id}.json").is_file():
        raise FileNotFoundError(dataset_id)
    directory = store.directory / "handoffs" / dataset_id
    records = [json.loads(path.read_text(encoding="utf-8"))
               for path in directory.glob("*.json")] if directory.exists() else []
    return sorted(records, key=lambda item: item["created_at"], reverse=True)


def load(store, dataset_id: str, handoff_id: str) -> dict:
    records = list_for_dataset(store, dataset_id)
    record = next((item for item in records if item.get("id") == handoff_id), None)
    if record is None:
        raise FileNotFoundError(handoff_id)
    raw = store.read_snapshot(dataset_id, record["data_version"])
    return {**record, "turtle": raw.decode("utf-8")}
