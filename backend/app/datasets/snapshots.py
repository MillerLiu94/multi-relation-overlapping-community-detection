"""Capture and read content-addressed RDF snapshots and their metadata."""
import hashlib
import json
import re

from ..errors import ConflictError, NotFoundError

_VERSION_PATTERN = re.compile(r"[a-f0-9]{64}")


def snapshot(store, identifier):
    root = store.collection()
    if not identifier.isalnum() or not root.exists(f"{identifier}.json"):
        raise NotFoundError("找不到指定的資料集。")
    try:
        data = root.read_bytes(f"{identifier}.ttl")
        problem = None
    except OSError as error:
        data, problem = None, str(error)
    version = hashlib.sha256(data if data is not None else b"\x00unreadable").hexdigest()
    versions = store.collection("versions", identifier)
    if data is not None and versions.write_bytes_once(f"{version}.ttl", data):
        try:
            metadata = root.read_json(f"{identifier}.json")
        except (OSError, json.JSONDecodeError):
            metadata = None
        if isinstance(metadata, dict):
            record = {"version": version, "dataset_metadata": metadata}
            versions.write_json_once(f"{version}.json", record)
    return version, data, problem


def snapshot_versions(store, identifier):
    if not identifier.isalnum():
        raise NotFoundError("找不到指定的資料集。")
    versions = store.collection("versions", identifier).names("*.ttl")
    return sorted(name for name in versions if _VERSION_PATTERN.fullmatch(name))


def read_snapshot(store, identifier, version):
    collection = _snapshot_collection(store, identifier, version)
    name = f"{version}.ttl"
    if not collection.exists(name):
        raise NotFoundError("找不到指定的資料版本。")
    data = collection.read_bytes(name)
    if hashlib.sha256(data).hexdigest() != version:
        raise ConflictError("已保存的原始 RDF 快照內容與版本識別不符。")
    return data


def read_snapshot_metadata(store, identifier, version):
    try:
        collection = _snapshot_collection(store, identifier, version)
        record = collection.read_json(f"{version}.json")
    except (OSError, ValueError):
        return None
    if isinstance(record, dict) and record.get("version") == version:
        metadata = record.get("dataset_metadata")
        if isinstance(metadata, dict):
            return metadata
    return None


def _snapshot_collection(store, identifier, version):
    if not identifier.isalnum() or not _VERSION_PATTERN.fullmatch(version):
        raise NotFoundError("找不到指定的資料集或資料版本。")
    return store.collection("versions", identifier)
