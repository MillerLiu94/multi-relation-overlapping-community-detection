"""Recalculate relationships against a retained RDF snapshot and rule version."""
import hashlib
import json
import re

from rdflib import Graph

from ..validation.history import snapshot
from .rule_history import available_rule_versions, project

VERSION_PATTERN = re.compile(r"[a-f0-9]{64}")


def relationship_source(store, identifier: str, data_version: str | None):
    metadata_path = store.directory / f"{identifier}.json"
    if not identifier.isalnum() or not metadata_path.is_file():
        raise FileNotFoundError(identifier)
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"資料集版本資訊無法讀取，無法安全重新計算：{error}") from error
    if not isinstance(metadata, dict):
        raise ValueError("資料集版本資訊必須為 JSON 物件。")
    current_version, current_data, read_problem = snapshot(store, identifier)
    version_dir = store.directory / "versions" / identifier
    versions = sorted(path.stem for path in version_dir.glob("*.ttl")
                      if VERSION_PATTERN.fullmatch(path.stem))
    selected_version = data_version or current_version
    if not VERSION_PATTERN.fullmatch(selected_version):
        raise FileNotFoundError(selected_version)
    if selected_version == current_version and current_data is not None:
        data = current_data
    elif selected_version == current_version:
        raise ValueError(f"無法使用目前資料重新計算：{read_problem or '資料檔案無法讀取'}")
    else:
        path = version_dir / f"{selected_version}.ttl"
        if selected_version not in versions or not path.is_file():
            raise FileNotFoundError(selected_version)
        try:
            data = path.read_bytes()
        except OSError as error:
            raise ValueError(f"無法讀取保留的資料版本 {selected_version[:12]}：{error}") from error
        if hashlib.sha256(data).hexdigest() != selected_version:
            raise ValueError(f"保留的資料內容與版本 {selected_version[:12]} 不一致。")
    try:
        graph = Graph().parse(data=data, format="turtle")
    except Exception as error:
        reason = read_problem or str(error)
        raise ValueError(f"無法使用資料版本 {selected_version[:12]} 重新計算：{reason}") from error
    snapshot_metadata_path = version_dir / f"{selected_version}.json"
    snapshot_metadata_available = False
    if selected_version == current_version:
        selected_metadata = metadata
    elif snapshot_metadata_path.is_file():
        try:
            record = json.loads(snapshot_metadata_path.read_text(encoding="utf-8"))
            selected_metadata = record.get("dataset_metadata") if record.get("version") == selected_version else None
            snapshot_metadata_available = isinstance(selected_metadata, dict)
        except (OSError, json.JSONDecodeError):
            selected_metadata = None
    else:
        selected_metadata = None
    if not isinstance(selected_metadata, dict):
        selected_metadata = {"generation_status": {"friends": "unknown", "blood": "unknown"}}
    return graph, selected_metadata, {
        "dataset_id": identifier,
        "data_version": selected_version,
        "current_data_version": current_version,
        "available_data_versions": versions,
        "snapshot_metadata_available": snapshot_metadata_available or selected_version == current_version,
    }


def person_relationship_history(store, identifier: str, rule_version: str | None,
                                data_version: str | None) -> dict:
    graph, metadata, versions = relationship_source(store, identifier, data_version)
    result = project(graph, metadata, rule_version)
    result.update({
        **versions,
        "available_rule_versions": available_rule_versions(),
        "recorded_rule_version": metadata.get("person_relationship_rule_version")
                                 or metadata.get("rule_version") or "unknown",
    })
    return result
