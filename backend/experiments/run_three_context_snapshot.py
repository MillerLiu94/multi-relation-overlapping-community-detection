"""執行三類別 RCA 第 1 輪快照、多輪固定點與輪數上限研究產物。"""
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from _locations import THREE_CONTEXT_RUNS
from rdflib import Graph

from app.relationship_analysis.multi_context import (
    build_snapshot, run_first_round, run_rounds,
)
from same_members_run import prepare_same_members
from three_context_cases import (
    SELECTION_FULL, SELECTION_NO_MEMBERSHIP, build_handoff, write_inputs,
)
from three_context_report import acceptance_checks
from three_context_rounds_report import rounds_acceptance_checks
from three_context_run_support import (
    SCRIPT, file_record, inference_source, manifest_payload,
    settings_payload, write_json,
)
from three_context_rules import comparison_rules
from three_context_summary import meeting_summary
from two_category_cases import (
    SELECTION_TWO_CATEGORY, build_two_category_handoff,
    write_two_category_inputs,
)

IDENTIFIER = "threeContextRca"
TWO_IDENTIFIER = "twoCategoryRca"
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
ROUND_CASE_SPECS = (
    {"key": "twoCategoryConvergence", "label": "兩類別收斂案例（選課雙向）",
     "kind": "two", "max_rounds": 4},
    {"key": "threeContextFixedPoint", "label": "三類別收斂案例（輪數上限 5）",
     "kind": "three", "max_rounds": 5, "selection": SELECTION_FULL},
    {"key": "threeContextLimitFour", "label": "三類別案例（輪數上限 4，未達固定點）",
     "kind": "three", "max_rounds": 4, "selection": SELECTION_FULL},
    {"key": "threeContextMembershipOffRounds",
     "label": "三類別案例（關閉社團成員兩方向，多輪）",
     "kind": "three", "max_rounds": 5, "selection": SELECTION_NO_MEMBERSHIP},
    {"key": "threeContextSameMembers",
     "label": "三類別案例（成員相同但新增來源別名）",
     "kind": "same_members", "max_rounds": 5, "selection": SELECTION_FULL},
)


def _load_snapshot(turtle, metadata, dataset_id, data_version, run_dir):
    source = inference_source(
        turtle, metadata, dataset_id, data_version, run_dir)
    graph = Graph().parse(data=turtle.read_bytes(), format="turtle")
    return build_snapshot(
        graph, dataset_id, data_version, inference_source=source)


def _case_payload(key, label, dataset_id, data_version, inputs, selection,
                  result, max_rounds, minimum_size=MINIMUM_SIZE):
    return {
        "case": key, "label": label, "dataset_id": dataset_id,
        "data_version": data_version, "inputs": inputs,
        "selection": selection, "minimum_size": minimum_size,
        "max_rounds": max_rounds, "result": result,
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
    snapshot = _load_snapshot(
        turtle, metadata, IDENTIFIER, data_version, run_dir)
    handoffs, handoff_files = {}, {}
    for mode in ("sparse", "dense", "incomplete"):
        handoff = build_handoff(snapshot["objects"], mode)
        handoffs[mode] = handoff
        path = inputs_dir / f"handoff-{mode}.json"
        write_json(path, handoff)
        handoff_files[mode] = path
    base_inputs = {
        "turtle": file_record(turtle, run_dir),
        "metadata": file_record(metadata, run_dir),
    }
    cases = {}
    for spec in CASE_SPECS:
        result = run_first_round(
            snapshot, handoffs[spec["handoff_mode"]], spec["selection"],
            minimum_size=MINIMUM_SIZE)
        inputs = {
            **base_inputs,
            "handoff": file_record(handoff_files[spec["handoff_mode"]], run_dir),
        }
        cases[spec["key"]] = _case_payload(
            spec["key"], spec["label"], IDENTIFIER, data_version, inputs,
            spec["selection"], result, 1)

    two_turtle, two_metadata = write_two_category_inputs(
        inputs_dir, TWO_IDENTIFIER)
    two_version = hashlib.sha256(two_turtle.read_bytes()).hexdigest()
    two_snapshot = _load_snapshot(
        two_turtle, two_metadata, TWO_IDENTIFIER, two_version, run_dir)
    two_handoff = build_two_category_handoff(two_snapshot["objects"])
    two_handoff_path = inputs_dir / "handoff-twoCategory-sparse.json"
    write_json(two_handoff_path, two_handoff)
    two_inputs = {
        "turtle": file_record(two_turtle, run_dir),
        "metadata": file_record(two_metadata, run_dir),
        "handoff": file_record(two_handoff_path, run_dir),
    }
    three_inputs = {
        **base_inputs,
        "handoff": file_record(handoff_files["sparse"], run_dir),
    }
    same_snapshot, same_handoff, same_id, same_version, same_inputs = (
        prepare_same_members(inputs_dir, run_dir, _load_snapshot))
    for spec in ROUND_CASE_SPECS:
        minimum_size = spec.get("minimum_size", MINIMUM_SIZE)
        if spec["kind"] == "two":
            result = run_rounds(
                two_snapshot, two_handoff, SELECTION_TWO_CATEGORY,
                minimum_size=minimum_size, max_rounds=spec["max_rounds"])
            cases[spec["key"]] = _case_payload(
                spec["key"], spec["label"], TWO_IDENTIFIER, two_version,
                two_inputs, SELECTION_TWO_CATEGORY, result, spec["max_rounds"],
                minimum_size)
        elif spec["kind"] == "same_members":
            result = run_rounds(
                same_snapshot, same_handoff, spec["selection"],
                minimum_size=minimum_size, max_rounds=spec["max_rounds"])
            cases[spec["key"]] = _case_payload(
                spec["key"], spec["label"], same_id, same_version,
                same_inputs, spec["selection"], result, spec["max_rounds"],
                minimum_size)
        else:
            result = run_rounds(
                snapshot, handoffs["sparse"], spec["selection"],
                minimum_size=minimum_size, max_rounds=spec["max_rounds"])
            cases[spec["key"]] = _case_payload(
                spec["key"], spec["label"], IDENTIFIER, data_version,
                three_inputs, spec["selection"], result, spec["max_rounds"],
                minimum_size)

    two_category_probe = run_rounds(
        two_snapshot, two_handoff, SELECTION_TWO_CATEGORY,
        minimum_size=MINIMUM_SIZE, max_rounds=5, stop_on_fixed_point=False)
    snapshot_acceptance = acceptance_checks(cases)
    round_acceptance = rounds_acceptance_checks(cases, two_category_probe)
    acceptance = {
        "checks": {**snapshot_acceptance["checks"],
                   **round_acceptance["checks"]},
        "passed": snapshot_acceptance["passed"] and round_acceptance["passed"],
    }
    if not acceptance["passed"]:
        failed = [key for key, value in acceptance["checks"].items() if not value]
        raise AssertionError(f"three-context acceptance failed: {failed}")
    result_payload = {
        "run_id": run_id, "created_at": created_at, "script": SCRIPT,
        "rules": comparison_rules(),
        "cases": cases, "acceptance": acceptance,
    }
    write_json(run_dir / "result.json", result_payload)
    write_json(run_dir / "settings.json",
               settings_payload(run_id, created_at, cases))
    (run_dir / "meeting-summary.md").write_text(
        meeting_summary(result_payload), encoding="utf-8", newline="\n")
    manifest = manifest_payload(run_id, created_at, result_payload)
    write_json(run_dir / "manifest.json", manifest)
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
