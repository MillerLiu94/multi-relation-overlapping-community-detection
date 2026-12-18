"""執行三類別 RCA 第 1 輪快照並保存可回查的研究產物。"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from _locations import THREE_CONTEXT_RUNS
from rdflib import Graph

from app.relationship_analysis.multi_context import build_snapshot, run_first_round
from three_context_cases import (
    SELECTION_FULL, SELECTION_NO_MEMBERSHIP, build_handoff, write_inputs,
)
from three_context_report import acceptance_checks
from three_context_rules import comparison_rules
from three_context_summary import meeting_summary

SCRIPT = "backend/experiments/run_three_context_snapshot.py"
IDENTIFIER = "threeContextRca"
MINIMUM_SIZE = 3
CASE_SPECS = (
    {"key": "threeContextSparse", "label": "三類別案例（稀疏交接）",
     "handoff_mode": "sparse", "selection": SELECTION_FULL},
    {"key": "threeContextDense", "label": "三類別案例（完整判讀交接）",
     "handoff_mode": "dense", "selection": SELECTION_FULL},
    {"key": "threeContextIncomplete", "label": "三類別案例（輸入不完整診斷）",
     "handoff_mode": "incomplete", "selection": SELECTION_FULL},
    {"key": "threeContextMembershipOff", "label": "三類別案例（關閉社團成員兩方向）",
     "handoff_mode": "sparse", "selection": SELECTION_NO_MEMBERSHIP},
)


def _write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def _file_record(path, run_dir):
    return {
        "path": path.relative_to(run_dir).as_posix(),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def _settings_payload(run_id, created_at, cases):
    settings_cases = {}
    for key, case in cases.items():
        result = case["result"]
        settings_cases[key] = {
            "case": key, "label": case["label"],
            "dataset_id": case["dataset_id"], "data_version": case["data_version"],
            "inputs": case["inputs"], "selection": case["selection"],
            "minimum_size": case["minimum_size"],
            "scaling_rule": result["scaling_rule"],
            "candidate_rule": result["candidate_rule"],
            "objects": result["objects"],
            "initial_lattice_id": result["initial_lattice_id"],
            "initial_lattices": {
                category: {"id": lattice["id"], "version": lattice["version"]}
                for category, lattice in result["initial_lattices"].items()},
            "selected_directions": result["selected_directions"],
            "pair_versions": result["pair_versions"],
            "status": result["status"], "status_label": result["status_label"],
        }
    return {
        "run_id": run_id, "created_at": created_at, "script": SCRIPT,
        "method": "three-context RCA first-round snapshot and handoff interpretation",
        "rules": comparison_rules(), "cases": settings_cases,
    }


def _manifest_payload(run_id, created_at, result):
    return {
        "run_id": run_id, "created_at": created_at, "script": SCRIPT,
        "command": f"python {SCRIPT}",
        "settings": "settings.json", "result": "result.json",
        "meeting_summary": "meeting-summary.md",
        "inputs": {key: case["inputs"] for key, case in result["cases"].items()},
        "cases": {key: {
            "label": case["label"],
            "dataset_id": case["dataset_id"],
            "data_version": case["data_version"],
            "status": case["result"]["status"],
            "status_label": case["result"]["status_label"],
            "candidate_count": len(case["result"]["candidates"]),
        } for key, case in result["cases"].items()},
        "acceptance_passed": result["acceptance"]["passed"],
    }


def run(output_root=None, run_id=None):
    root = Path(output_root) if output_root is not None else THREE_CONTEXT_RUNS
    now = datetime.now(timezone.utc)
    created_at = now.isoformat()
    run_id = run_id or now.strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]
    run_dir = root / run_id
    inputs_dir = run_dir / "inputs"
    inputs_dir.mkdir(parents=True, exist_ok=False)
    turtle, metadata = write_inputs(inputs_dir, IDENTIFIER)
    data_version = hashlib.sha256(turtle.read_bytes()).hexdigest()
    metadata_sha256 = hashlib.sha256(metadata.read_bytes()).hexdigest()
    dataset_metadata = json.loads(metadata.read_text(encoding="utf-8"))
    graph = Graph().parse(data=turtle.read_bytes(), format="turtle")
    inference_source = {
        "input_source": "fixed_rdf_snapshot", "dataset_id": IDENTIFIER,
        "data_version": data_version,
        "rdf_snapshot": {
            "path": f"inputs/{turtle.name}", "sha256": data_version,
        },
        "dataset_metadata": {
            "path": f"inputs/{metadata.name}", "sha256": metadata_sha256,
            "generator_version": dataset_metadata.get("generator_version"),
            "generation_status": dataset_metadata.get("generation_status"),
        },
        "source_analysis": {
            "rule_version": None, "strategy_version": None, "schema_version": None,
        },
    }
    snapshot = build_snapshot(
        graph, IDENTIFIER, data_version, inference_source=inference_source)
    handoffs, handoff_files = {}, {}
    for mode in ("sparse", "dense", "incomplete"):
        handoff = build_handoff(snapshot["objects"], mode)
        handoffs[mode] = handoff
        path = inputs_dir / f"handoff-{mode}.json"
        _write_json(path, handoff)
        handoff_files[mode] = path
    base_inputs = {
        "turtle": _file_record(turtle, run_dir),
        "metadata": _file_record(metadata, run_dir),
    }
    cases = {}
    for spec in CASE_SPECS:
        result = run_first_round(
            snapshot, handoffs[spec["handoff_mode"]], spec["selection"],
            minimum_size=MINIMUM_SIZE)
        inputs = {
            **base_inputs,
            "handoff": _file_record(handoff_files[spec["handoff_mode"]], run_dir),
        }
        cases[spec["key"]] = {
            "case": spec["key"], "label": spec["label"],
            "dataset_id": IDENTIFIER, "data_version": data_version,
            "inputs": inputs, "selection": spec["selection"],
            "minimum_size": MINIMUM_SIZE, "result": result,
        }
    acceptance = acceptance_checks(cases)
    if not acceptance["passed"]:
        failed = [key for key, value in acceptance["checks"].items() if not value]
        raise AssertionError(f"three-context acceptance failed: {failed}")
    result_payload = {
        "run_id": run_id, "created_at": created_at, "script": SCRIPT,
        "rules": comparison_rules(), "cases": cases, "acceptance": acceptance,
    }
    _write_json(run_dir / "result.json", result_payload)
    _write_json(run_dir / "settings.json",
                _settings_payload(run_id, created_at, cases))
    (run_dir / "meeting-summary.md").write_text(
        meeting_summary(result_payload), encoding="utf-8", newline="\n")
    manifest = _manifest_payload(run_id, created_at, result_payload)
    _write_json(run_dir / "manifest.json", manifest)
    return {
        "run_id": run_id, "run_dir": str(run_dir), "result": result_payload,
        "result_path": str(run_dir / "result.json"),
        "manifest_path": str(run_dir / "manifest.json"),
    }


def main():
    info = run()
    print(Path(info["manifest_path"]))


if __name__ == "__main__":
    main()
