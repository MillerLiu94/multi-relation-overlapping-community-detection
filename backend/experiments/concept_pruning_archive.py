"""從 Section 6 六人正式 E5 基準封存一輪 RCA 縮放後脈絡。"""
import hashlib
from pathlib import Path

from _locations import CANDIDATE_SCOPE_RUNS
from concept_pruning_context import (
    CONTEXT_FORMAT_VERSION, path_record, read_json, validate_context,
)
from concept_pruning_record_context import (
    CANDIDATE_CLUSTERING_RULE, CANDIDATE_CLUSTERING_VERSION,
    distance_from_record, scaled_matrix_from_bytes, settings_from_record,
    source_from_record,
)

SECTION6_RUN_ID = "20261218T061026Z-71b1f5d3"
SECTION6_CASE = "sixPerson"


def section6_paths(source_root=None):
    root = (Path(source_root) if source_root is not None
            else CANDIDATE_SCOPE_RUNS / SECTION6_RUN_ID)
    result_path = root / "result.json"
    result = read_json(result_path)
    case = result["cases"][SECTION6_CASE]
    return {
        "root": root, "result": result_path,
        "record": root / case["records"]["original_record"],
        "meeting_summary": root / "meeting-summary.md",
    }


def load_section6_formal_record(source_root=None):
    return read_json(section6_paths(source_root)["record"])


def _scaled_matrix(root, record):
    data_version = record["config"]["data_version"]
    turtle = (
        root / "records" / "versions" / record["dataset_id"]
        / f"{data_version}.ttl")
    data = turtle.read_bytes()
    if hashlib.sha256(data).hexdigest() != data_version:
        raise ValueError("原始 RDF 快照雜湊與資料版本不一致。")
    return scaled_matrix_from_bytes(data, record)


def _distance(record):
    return distance_from_record(record)


def _source(record):
    return source_from_record(record)


def _settings(record, distance):
    return settings_from_record(record, distance)


def build_section6_context(source_root=None):
    paths = section6_paths(source_root)
    record = read_json(paths["record"])
    data_version = record["config"]["data_version"]
    turtle = paths["root"] / "records" / "versions" / record["dataset_id"] / f"{data_version}.ttl"
    distance = _distance(record)
    baseline = {
        "candidate_scope_run_id": paths["root"].name,
        "formal_e5_run_id": record["id"],
        "e4_run_id": record["e4_run_id"],
        "parent_run_id": record.get("parent_run_id"),
        "dataset_id": record["dataset_id"],
        "data_version": data_version,
        "comparison_kind": record.get("comparison_kind"),
        "formal_e5": record.get("formal_e5"),
        "record": path_record(paths["record"]),
        "source_turtle": path_record(turtle),
        "candidate_scope_result": path_record(paths["result"]),
        "meeting_summary": path_record(paths["meeting_summary"]),
    }
    context = {
        "format_version": CONTEXT_FORMAT_VERSION,
        "dataset_id": record["dataset_id"],
        "data_version": data_version,
        "source": _source(record),
        "formal_e5_baseline": baseline,
        "matrix": _scaled_matrix(paths["root"], record),
        "distance": distance,
        "settings": _settings(record, distance),
    }
    return validate_context(context)
