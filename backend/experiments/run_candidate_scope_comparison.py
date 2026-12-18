"""重跑正式 E5 候選範圍對照，並保存可回查的執行產物。"""
import hashlib
import shutil
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from _locations import CANDIDATE_SCOPE_RUNS
from fastapi.testclient import TestClient

from app.datasets.store import DatasetStore
from app.http import routes
from app.lattices.service import create as create_lattices
from app.main import app
from app.relationship_analysis.candidate_experiments import _candidate_result
from candidate_scope_analysis import build_case_result
from candidate_scope_cases import CASE_SPECS, write_inputs
from candidate_scope_report import (
    acceptance_checks, comparison_rules, regression_summary, write_json,
)
from candidate_scope_summary import meeting_summary

SCRIPT = "backend/experiments/run_candidate_scope_comparison.py"
THRESHOLDS = [0.5]
MINIMUM_SIZE = 3
PERIOD = ("2026-01-01", "2026-01-31")
SELECTED_TYPES = ["R1", "R2", "R3", "R4"]


def _post(client, path, payload=None):
    response = client.post(path, json=payload or {})
    if response.status_code != 201:
        raise RuntimeError(f"{path}: {response.status_code} {response.text}")
    return response.json()


def _get(client, path):
    response = client.get(path)
    if response.status_code != 200:
        raise RuntimeError(f"{path}: {response.status_code} {response.text}")
    return response.json()


def _file_record(path, run_dir):
    return {
        "path": path.relative_to(run_dir).as_posix(),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def _request_payload(validation):
    return {
        "mode": "E5", "data_version": validation["version"],
        "selected_types": SELECTED_TYPES, "thresholds": THRESHOLDS,
        "minimum_size": MINIMUM_SIZE, "events": [],
        "start_date": PERIOD[0], "end_date": PERIOD[1],
        "observation_coverage": "complete",
    }


def _run_case(client, store, run_dir, spec):
    identifier = spec["identifier"]
    turtle, metadata = write_inputs(run_dir / "inputs", identifier, spec["key"])
    store.directory.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(turtle, store.directory / f"{identifier}.ttl")
    shutil.copyfile(metadata, store.directory / f"{identifier}.json")
    base = f"/api/datasets/{identifier}"
    validation = _post(client, base + "/validations")
    if not validation["passed"]:
        raise RuntimeError(f"{identifier} input validation failed: {validation['issues']}")
    create_lattices(store, identifier)
    experiments = base + "/relationship-analysis/experiments"
    original = _post(client, experiments, _request_payload(validation))
    fetched = _get(client, f"{experiments}/{original['id']}")
    replay = _post(client, f"{experiments}/{original['id']}/replay")
    fetched_replay = _get(client, f"{experiments}/{replay['id']}")
    baseline_candidates = original["rca"]["candidates"]
    recomputed = [_candidate_result(e4, baseline_candidates, rca=original["rca"])
                  for e4 in original["e4_results"]]
    inputs = {
        "turtle": _file_record(turtle, run_dir),
        "metadata": _file_record(metadata, run_dir),
    }
    records = {
        "original_run_id": original["id"], "replay_run_id": replay["id"],
        "original_record": f"records/community-experiments/{identifier}/{original['id']}.json",
        "replay_record": f"records/community-experiments/{identifier}/{replay['id']}.json",
    }
    regression = regression_summary(spec, original, fetched, replay, fetched_replay)
    case = build_case_result(
        spec, original, validation, inputs, records,
        recomputed == original["results"], regression)
    case["acceptance"] = acceptance_checks(spec, case)
    if not case["acceptance"]["passed"]:
        failed = [key for key, value in case["acceptance"]["checks"].items() if not value]
        raise AssertionError(f"{spec['key']} acceptance failed: {failed}")
    return case


def _settings_payload(run_id, created_at, result):
    cases = {}
    for key, case in result["cases"].items():
        cases[key] = {
            "dataset_id": case["dataset_id"], "data_version": case["data_version"],
            "validation": case["validation"], "inputs": case["inputs"],
            "records": case["records"], **case["settings"],
        }
    return {
        "run_id": run_id, "created_at": created_at, "script": SCRIPT,
        "method": "formal E5 one-round candidate-scope comparison",
        "comparison": comparison_rules(), "cases": cases,
    }


def _manifest_payload(run_id, created_at, result):
    return {
        "run_id": run_id, "created_at": created_at, "script": SCRIPT,
        "command": f"python {SCRIPT}", "store": "records",
        "settings": "settings.json", "result": "result.json",
        "meeting_summary": "meeting-summary.md",
        "inputs": {key: case["inputs"] for key, case in result["cases"].items()},
        "cases": {key: {
            "dataset_id": case["dataset_id"], "data_version": case["data_version"],
            "validation_id": case["validation"]["id"],
            "initial_lattice_id": case["initial_lattice_id"],
            "original_run_id": case["records"]["original_run_id"],
            "replay_run_id": case["records"]["replay_run_id"],
            "original_record": case["records"]["original_record"],
            "replay_record": case["records"]["replay_record"],
        } for key, case in result["cases"].items()},
        "acceptance_passed": result["acceptance"]["passed"],
    }


def run(output_root=None, run_id=None):
    root = Path(output_root) if output_root is not None else CANDIDATE_SCOPE_RUNS
    now = datetime.now(timezone.utc)
    created_at = now.isoformat()
    run_id = run_id or now.strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]
    run_dir = root / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    store = DatasetStore(run_dir / "records")
    original_store = routes.store
    routes.store = store
    try:
        with TestClient(app) as client:
            cases = {spec["key"]: _run_case(client, store, run_dir, spec)
                     for spec in CASE_SPECS}
    finally:
        routes.store = original_store
    acceptance = {
        "passed": all(case["acceptance"]["passed"] for case in cases.values()),
        "cases": {key: case["acceptance"]["passed"] for key, case in cases.items()},
    }
    result = {
        "run_id": run_id, "created_at": created_at, "script": SCRIPT,
        "rules": comparison_rules(), "cases": cases, "acceptance": acceptance,
    }
    write_json(run_dir / "result.json", result)
    write_json(run_dir / "settings.json", _settings_payload(run_id, created_at, result))
    (run_dir / "meeting-summary.md").write_text(
        meeting_summary(result), encoding="utf-8", newline="\n")
    manifest = _manifest_payload(run_id, created_at, result)
    write_json(run_dir / "manifest.json", manifest)
    return {
        "run_id": run_id, "run_dir": str(run_dir), "result": result,
        "result_path": str(run_dir / "result.json"),
        "manifest_path": str(run_dir / "manifest.json"),
    }


def main():
    info = run()
    print(Path(info["manifest_path"]))


if __name__ == "__main__":
    main()
