"""從原紀錄提高輪數上限重跑，並保存獨立紀錄與原執行參照。"""
import shutil
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.relationship_analysis.multi_context import run_rounds
from three_context_rerun_record import (
    INPUT_LABELS, extract_record_basis, file_sha256, load_handoff,
    source_reference, verify_input_file,
)
from three_context_rerun_report import rerun_acceptance_checks
from three_context_rerun_summary import rerun_meeting_summary
from three_context_rules import comparison_rules
from three_context_run_support import settings_case, write_json

SCRIPT = "backend/experiments/run_three_context_rerun.py"


def _snapshot_from_basis(basis):
    return {
        "dataset_id": basis["dataset_id"], "data_version": basis["data_version"],
        "inference_source": basis["inference_source"],
        "objects": basis["objects"], "contexts": basis["formal_contexts"],
        "initial_lattices": basis["initial_lattices"],
        "initial_lattice_id": basis["initial_lattice_id"],
    }


def _case_payload(basis, max_rounds, inputs, result):
    return {
        "case": basis["case_key"],
        "label": (
            f"三類別案例（原輪數上限 {basis['max_rounds']} 提高至 "
            f"{max_rounds} 輪重跑）"),
        "dataset_id": basis["dataset_id"],
        "data_version": basis["data_version"],
        "inputs": inputs, "selection": basis["selection"],
        "minimum_size": basis["minimum_size"],
        "max_rounds": max_rounds, "result": result,
    }


def _copy_inputs(basis, source_dir, run_dir):
    copied = {}
    for kind in ("turtle", "metadata", "handoff"):
        record = basis["inputs"][kind]
        source = verify_input_file(source_dir, record, kind)
        destination = run_dir / record["path"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        if file_sha256(destination) != record["sha256"]:
            raise ValueError(
                f"複製{INPUT_LABELS[kind]}檔後雜湊不符：{record['path']}")
        copied[kind] = dict(record)
    return copied


def _settings_payload(run_id, created_at, reference, cases):
    return {
        "run_id": run_id, "created_at": created_at, "script": SCRIPT,
        "method": "three-context RCA rerun with higher round limit from saved record",
        "source_record": reference, "rules": comparison_rules(),
        "cases": {
            key: settings_case(case) for key, case in cases.items()},
    }


def _manifest_payload(run_id, created_at, reference, result):
    cases = {}
    for key, case in result["cases"].items():
        case_result = case["result"]
        item = {
            "label": case["label"], "dataset_id": case["dataset_id"],
            "data_version": case["data_version"],
            "status": case_result["status"],
            "status_label": case_result["status_label"],
            "candidate_count": len(case_result["candidates"]),
            "max_rounds": case["max_rounds"],
        }
        if "fixed_point_reached" in case_result:
            item["fixed_point_reached"] = case_result["fixed_point_reached"]
            item["fixed_point_round"] = case_result["fixed_point_round"]
            item["rounds_executed"] = case_result["rounds_executed"]
        cases[key] = item
    return {
        "run_id": run_id, "created_at": created_at, "script": SCRIPT,
        "command": f"python {SCRIPT}",
        "settings": "settings.json", "result": "result.json",
        "meeting_summary": "meeting-summary.md",
        "source_record": reference,
        "inputs": {key: case["inputs"] for key, case in result["cases"].items()},
        "cases": cases, "acceptance_passed": result["acceptance"]["passed"],
    }


def rerun_record(source_run_dir, case_key, max_rounds, output_root=None,
                 run_id=None, *, expected_fixed_point_round=None,
                 expected_candidate_names=None):
    source_dir = Path(source_run_dir)
    basis = extract_record_basis(source_dir, case_key)
    if type(max_rounds) is not int or max_rounds <= basis["max_rounds"]:
        raise ValueError(
            f"新的輪數上限必須是大於原輪數上限 {basis['max_rounds']} 的整數。")
    root = Path(output_root) if output_root is not None else source_dir.parent
    now = datetime.now(timezone.utc)
    created_at = now.isoformat()
    run_id = run_id or now.strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]
    run_dir = root / run_id
    if run_dir.exists():
        raise FileExistsError(f"執行紀錄目錄已存在：{run_dir}")
    reference = source_reference(basis, source_dir, run_dir)
    handoff = load_handoff(basis, source_dir)
    result = run_rounds(
        _snapshot_from_basis(basis), handoff, basis["selection"],
        minimum_size=basis["minimum_size"], max_rounds=max_rounds)
    case_inputs = {
        kind: dict(basis["inputs"][kind])
        for kind in ("turtle", "metadata", "handoff")}
    case = _case_payload(basis, max_rounds, case_inputs, result)
    checks = rerun_acceptance_checks(
        case, basis, reference, source_dir, run_dir,
        expected_fixed_point_round=expected_fixed_point_round,
        expected_candidate_names=expected_candidate_names)
    if not all(checks.values()):
        failed = [key for key, value in checks.items() if not value]
        raise AssertionError(f"three-context rerun acceptance failed: {failed}")
    run_dir.mkdir(parents=True, exist_ok=False)
    case["inputs"] = _copy_inputs(basis, source_dir, run_dir)
    acceptance = {"checks": checks, "passed": True}
    result_payload = {
        "run_id": run_id, "created_at": created_at, "script": SCRIPT,
        "rules": comparison_rules(), "source_record": reference,
        "cases": {case_key: case}, "acceptance": acceptance,
    }
    write_json(run_dir / "result.json", result_payload)
    write_json(
        run_dir / "settings.json",
        _settings_payload(run_id, created_at, reference, result_payload["cases"]))
    (run_dir / "meeting-summary.md").write_text(
        rerun_meeting_summary(result_payload, basis),
        encoding="utf-8", newline="\n")
    manifest = _manifest_payload(
        run_id, created_at, reference, result_payload)
    write_json(run_dir / "manifest.json", manifest)
    return {
        "run_id": run_id, "run_dir": str(run_dir),
        "result": result_payload,
        "result_path": str(run_dir / "result.json"),
        "manifest_path": str(run_dir / "manifest.json"),
    }
