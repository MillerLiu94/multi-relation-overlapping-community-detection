"""三類別研究執行的輸入、設定、清單與推論來源紀錄。"""
import hashlib
import json
from pathlib import Path

from three_context_rules import comparison_rules

SCRIPT = "backend/experiments/run_three_context_snapshot.py"
INPUT_KINDS = ("turtle", "metadata", "handoff")
INPUT_LABELS = {
    "turtle": "RDF 快照", "metadata": "中繼資料", "handoff": "配對交接",
}
SNAPSHOT_FIELDS = (
    "dataset_id", "data_version", "objects", "formal_contexts",
    "initial_lattices", "initial_lattice_id", "inference_source",
)
DIRECTION_FIELDS = (
    "selected_directions", "pair_versions", "diagnostics", "reason",
)
RECORD_RESULT_FIELDS = (
    *SNAPSHOT_FIELDS, *DIRECTION_FIELDS,
    "candidate_rule", "scaling_rule", "status", "status_label",
)
SETTINGS_RESULT_FIELDS = (
    "scaling_rule", "candidate_rule", "objects", "initial_lattice_id",
    "selected_directions", "pair_versions", "status", "status_label",
)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def file_record(path, run_dir):
    return {
        "path": path.relative_to(run_dir).as_posix(),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def inference_source(turtle, metadata, dataset_id, data_version, run_dir):
    metadata_sha256 = hashlib.sha256(metadata.read_bytes()).hexdigest()
    dataset_metadata = json.loads(metadata.read_text(encoding="utf-8"))
    return {
        "input_source": "fixed_rdf_snapshot", "dataset_id": dataset_id,
        "data_version": data_version,
        "rdf_snapshot": {
            "path": turtle.relative_to(run_dir).as_posix(),
            "sha256": data_version,
        },
        "dataset_metadata": {
            "path": metadata.relative_to(run_dir).as_posix(),
            "sha256": metadata_sha256,
            "generator_version": dataset_metadata.get("generator_version"),
            "generation_status": dataset_metadata.get("generation_status"),
        },
        "source_analysis": {
            "rule_version": None, "strategy_version": None, "schema_version": None,
        },
    }


def settings_case(case):
    result = case["result"]
    record = {
        "case": case["case"], "label": case["label"],
        "dataset_id": case["dataset_id"], "data_version": case["data_version"],
        "inputs": case["inputs"], "selection": case["selection"],
        "minimum_size": case["minimum_size"],
        "max_rounds": case.get("max_rounds", result.get("max_rounds", 1)),
        "initial_lattices": {
            category: {"id": lattice["id"], "version": lattice["version"]}
            for category, lattice in result["initial_lattices"].items()},
    }
    for field in SETTINGS_RESULT_FIELDS:
        record[field] = result[field]
    if "rounds_executed" in result:
        record["rounds_executed"] = result["rounds_executed"]
    if "fixed_point" in result:
        fixed = result["fixed_point"]
        record["fixed_point_reached"] = result["fixed_point_reached"]
        record["fixed_point_round"] = result["fixed_point_round"]
        record["fixed_point"] = {
            "reached": fixed["reached"], "status": fixed["status"],
            "status_label": fixed["status_label"], "round": fixed["round"],
            "stop_round": fixed["stop_round"],
        }
    return record


def settings_payload(run_id, created_at, cases, *, script=SCRIPT,
                     method="three-context RCA first-round snapshot and multi-round fixed point",
                     source_record=None):
    payload = {
        "run_id": run_id, "created_at": created_at, "script": script,
        "method": method, "rules": comparison_rules(),
        "cases": {key: settings_case(case) for key, case in cases.items()},
    }
    if source_record is not None:
        payload["source_record"] = source_record
    return payload


def manifest_payload(run_id, created_at, result, *, script=SCRIPT,
                     source_record=None):
    case_entries = {}
    for key, case in result["cases"].items():
        item = {
            "label": case["label"],
            "dataset_id": case["dataset_id"],
            "data_version": case["data_version"],
            "status": case["result"]["status"],
            "status_label": case["result"]["status_label"],
            "candidate_count": len(case["result"]["candidates"]),
            "max_rounds": case.get("max_rounds", 1),
        }
        if "fixed_point_reached" in case["result"]:
            item["fixed_point_reached"] = case["result"]["fixed_point_reached"]
            item["fixed_point_round"] = case["result"]["fixed_point_round"]
            item["rounds_executed"] = case["result"]["rounds_executed"]
        case_entries[key] = item
    payload = {
        "run_id": run_id, "created_at": created_at, "script": script,
        "command": f"python {script}",
        "settings": "settings.json", "result": "result.json",
        "meeting_summary": "meeting-summary.md",
        "inputs": {key: case["inputs"] for key, case in result["cases"].items()},
        "cases": case_entries,
        "acceptance_passed": result["acceptance"]["passed"],
    }
    if source_record is not None:
        payload["source_record"] = source_record
    return payload
