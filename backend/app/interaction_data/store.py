"""Immutable content-addressed storage for interaction-data versions."""
import hashlib
import json
import re
from datetime import datetime, timezone

from ..errors import NotFoundError

VERSION = re.compile(r"interaction-v1-[a-f0-9]{64}")
FIELDS = ("dataset_id", "data_version", "event_period", "observation_coverage", "events")


def _encoded(record):
    return json.dumps(record, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _identifier(record):
    return "interaction-v1-" + hashlib.sha256(_encoded(record)).hexdigest()


def _collection(store, dataset_id):
    if not dataset_id.isalnum():
        raise NotFoundError("找不到這份資料集。")
    return store.collection("interaction-data-versions", dataset_id)


def save_version(store, dataset_id, content):
    body = {"dataset_id": dataset_id, **{key: content[key] for key in FIELDS[1:]}}
    version = _identifier(body)
    collection = _collection(store, dataset_id)
    name = f"{version}.json"
    if collection.exists(name):
        return load_version(store, dataset_id, version)
    record = {"id": version, **body,
              "created_at": datetime.now(timezone.utc).isoformat()}
    collection.write_json_once(name, record, indent=2)
    return load_version(store, dataset_id, version)


def load_version(store, dataset_id, version):
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise NotFoundError("找不到指定的互動事件資料版本。")
    collection = _collection(store, dataset_id)
    try:
        record = collection.read_json(f"{version}.json")
    except FileNotFoundError as error:
        raise NotFoundError("找不到指定的互動事件資料版本。") from error
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError("互動事件資料版本損毀或無法讀取。") from error
    body = {key: record.get(key) for key in FIELDS}
    if record.get("id") != version or _identifier(body) != version:
        raise ValueError("互動事件資料內容與版本識別碼不一致。")
    return record


def list_versions(store, dataset_id):
    collection = _collection(store, dataset_id)
    records = [load_version(store, dataset_id, name)
               for name in collection.names("interaction-v1-*.json")]
    return sorted(records, key=lambda item: (item["created_at"], item["id"]), reverse=True)
