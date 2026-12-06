"""Immutable content-addressed storage for interaction-data versions."""
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from uuid import uuid4


VERSION = re.compile(r"interaction-v1-[a-f0-9]{64}")
FIELDS = ("dataset_id", "data_version", "event_period", "observation_coverage", "events")


def _encoded(record):
    return json.dumps(record, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _identifier(record):
    return "interaction-v1-" + hashlib.sha256(_encoded(record)).hexdigest()


def _directory(store, dataset_id):
    if not dataset_id.isalnum():
        raise FileNotFoundError(dataset_id)
    return store.directory / "interaction-data-versions" / dataset_id


def save_version(store, dataset_id, content):
    body = {"dataset_id": dataset_id, **{key: content[key] for key in FIELDS[1:]}}
    version = _identifier(body)
    directory = _directory(store, dataset_id)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{version}.json"
    if path.is_file():
        return load_version(store, dataset_id, version)
    record = {"id": version, **body,
              "created_at": datetime.now(timezone.utc).isoformat()}
    temporary = path.with_name(f"{path.name}.{uuid4().hex}.tmp")
    temporary.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        os.link(temporary, path)
    except FileExistsError:
        pass
    finally:
        temporary.unlink(missing_ok=True)
    return load_version(store, dataset_id, version)


def load_version(store, dataset_id, version):
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise FileNotFoundError(version)
    path = _directory(store, dataset_id) / f"{version}.json"
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise FileNotFoundError(version) from error
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError("互動事件資料版本損毀或無法讀取。") from error
    body = {key: record.get(key) for key in FIELDS}
    if record.get("id") != version or _identifier(body) != version:
        raise ValueError("互動事件資料內容與版本識別碼不一致。")
    return record


def list_versions(store, dataset_id):
    directory = _directory(store, dataset_id)
    if not directory.exists():
        return []
    records = [load_version(store, dataset_id, path.stem)
               for path in directory.glob("interaction-v1-*.json")]
    return sorted(records, key=lambda item: (item["created_at"], item["id"]), reverse=True)
