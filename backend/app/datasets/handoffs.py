"""Persist and retrieve exact raw RDF inputs handed to downstream modules."""
from datetime import datetime, timezone
from uuid import uuid4

from ..errors import NotFoundError


def create(store, dataset_id: str, data_version: str, schema_version: str) -> dict:
    try:
        store.read_snapshot(dataset_id, data_version)
    except NotFoundError as error:
        raise NotFoundError("找不到指定的原始 RDF 快照，未使用目前版本。") from error
    if not schema_version.strip():
        raise ValueError("Schema 版本不可為空。")
    record = {
        "id": uuid4().hex,
        "dataset_id": dataset_id,
        "data_version": data_version,
        "schema_version": schema_version.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    store.collection("handoffs", dataset_id).write_json(
        f"{record['id']}.json", record, indent=2)
    return record


def list_for_dataset(store, dataset_id: str) -> list[dict]:
    if not dataset_id.isalnum() or not store.collection().exists(f"{dataset_id}.json"):
        raise NotFoundError("找不到這份資料集。")
    collection = store.collection("handoffs", dataset_id)
    records = [collection.read_json(f"{name}.json") for name in collection.names("*.json")]
    return sorted(records, key=lambda item: item["created_at"], reverse=True)


def load(store, dataset_id: str, handoff_id: str) -> dict:
    records = list_for_dataset(store, dataset_id)
    record = next((item for item in records if item.get("id") == handoff_id), None)
    if record is None:
        raise NotFoundError("找不到指定的交接紀錄。")
    try:
        raw = store.read_snapshot(dataset_id, record["data_version"])
    except NotFoundError as error:
        raise NotFoundError("找不到指定的交接或原始 RDF 快照。") from error
    return {**record, "turtle": raw.decode("utf-8")}
