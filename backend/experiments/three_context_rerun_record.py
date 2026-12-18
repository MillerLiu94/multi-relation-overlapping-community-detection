"""從未達固定點的研究紀錄取回固定輸入、設定與原執行參照。"""
import hashlib
import json
import os
from pathlib import Path

from app.relationship_analysis.multi_context.statuses import (
    LIMIT_LABEL, LIMIT_REACHED,
)

INPUT_LABELS = {
    "turtle": "RDF 快照", "metadata": "中繼資料", "handoff": "配對交接",
}


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read_json(path):
    if not path.is_file():
        raise ValueError(f"找不到紀錄檔案：{path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _safe_relative_path(value):
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"輸入檔路徑必須是紀錄目錄內的相對路徑：{value}")
    return path


def verify_input_file(run_dir, record, kind):
    label = INPUT_LABELS[kind]
    if not isinstance(record, dict) or "path" not in record or "sha256" not in record:
        raise ValueError(f"原紀錄缺少{label}輸入檔資料。")
    path = Path(run_dir) / _safe_relative_path(record["path"])
    if not path.is_file():
        raise ValueError(f"找不到原紀錄的{label}檔：{record['path']}")
    if file_sha256(path) != record["sha256"]:
        raise ValueError(f"原紀錄的{label}檔雜湊不符：{record['path']}")
    return path


def _verify_inputs(source_dir, inputs):
    if not isinstance(inputs, dict):
        raise ValueError("原紀錄缺少輸入檔清單。")
    for kind in ("turtle", "metadata", "handoff"):
        verify_input_file(source_dir, inputs.get(kind), kind)
    return inputs


def _settings_consistency(case, settings_case, recorded, inputs, max_rounds):
    expected = {
        "dataset_id": case.get("dataset_id"),
        "data_version": case.get("data_version"),
        "inputs": inputs, "selection": case.get("selection"),
        "minimum_size": case.get("minimum_size"), "max_rounds": max_rounds,
        "candidate_rule": recorded.get("candidate_rule"),
        "scaling_rule": recorded.get("scaling_rule"),
        "objects": recorded.get("objects"),
        "initial_lattice_id": recorded.get("initial_lattice_id"),
        "selected_directions": recorded.get("selected_directions"),
        "pair_versions": recorded.get("pair_versions"),
        "status": recorded.get("status"),
        "status_label": recorded.get("status_label"),
    }
    for field, value in expected.items():
        if settings_case.get(field) != value:
            raise ValueError(f"原紀錄的結果與設定不一致：{field}")
    lattices = {
        category: {"id": lattice["id"], "version": lattice["version"]}
        for category, lattice in recorded["initial_lattices"].items()
    }
    if settings_case.get("initial_lattices") != lattices:
        raise ValueError("原紀錄的結果與設定不一致：initial_lattices")


def load_handoff(basis, source_dir):
    record = basis["inputs"]["handoff"]
    path = verify_input_file(source_dir, record, "handoff")
    return json.loads(path.read_text(encoding="utf-8"))


def extract_record_basis(source_run_dir, case_key):
    source_dir = Path(source_run_dir)
    result_doc = _read_json(source_dir / "result.json")
    settings = _read_json(source_dir / "settings.json")
    cases = result_doc.get("cases") or {}
    if case_key not in cases:
        raise ValueError(f"原紀錄找不到案例：{case_key}")
    case = cases[case_key]
    recorded = case.get("result") or {}
    status = recorded.get("status")
    if status != LIMIT_REACHED:
        raise ValueError(
            "只有狀態為未達固定點的執行紀錄可提高輪數上限重跑"
            f"（目前：{recorded.get('status_label')}）。")
    settings_case = (settings.get("cases") or {}).get(case_key)
    if settings_case is None:
        raise ValueError(f"原設定檔找不到案例：{case_key}")
    if settings.get("run_id") != result_doc.get("run_id"):
        raise ValueError("原紀錄的結果與設定執行識別不一致。")
    if not isinstance(recorded.get("initial_lattices"), dict) or not recorded:
        raise ValueError("原紀錄缺少必要結果欄位。")
    inputs = _verify_inputs(source_dir, case.get("inputs"))
    data_version = case.get("data_version")
    if data_version != recorded.get("data_version"):
        raise ValueError("原紀錄的資料版本不一致。")
    if inputs["turtle"]["sha256"] != data_version:
        raise ValueError("原紀錄的 RDF 快照雜湊與資料版本不一致。")
    max_rounds = case.get("max_rounds")
    if max_rounds != recorded.get("max_rounds"):
        raise ValueError("原紀錄的輪數上限不一致。")
    _settings_consistency(
        case, settings_case, recorded, inputs, max_rounds)
    rounds = recorded.get("rounds") or []
    source_record = {
        "run_id": result_doc.get("run_id"),
        "case": case_key,
        "result_sha256": file_sha256(source_dir / "result.json"),
        "max_rounds": max_rounds,
        "status": status,
        "status_label": recorded.get("status_label", LIMIT_LABEL),
        "rounds": [
            {"round": row.get("round"),
             "pointer": f"/cases/{case_key}/result/rounds/{index}"}
            for index, row in enumerate(rounds)
        ],
    }
    return {
        "case_key": case_key, "label": case.get("label"),
        "dataset_id": case.get("dataset_id"),
        "data_version": data_version, "inputs": inputs,
        "selection": case.get("selection"),
        "minimum_size": case.get("minimum_size"),
        "max_rounds": max_rounds, "status": status,
        "status_label": recorded.get("status_label"),
        "candidate_rule": recorded.get("candidate_rule"),
        "scaling_rule": recorded.get("scaling_rule"),
        "objects": recorded.get("objects"),
        "formal_contexts": recorded.get("formal_contexts"),
        "initial_lattices": recorded.get("initial_lattices"),
        "initial_lattice_id": recorded.get("initial_lattice_id"),
        "inference_source": recorded.get("inference_source"),
        "selected_directions": recorded.get("selected_directions"),
        "pair_versions": recorded.get("pair_versions"),
        "diagnostics": recorded.get("diagnostics"),
        "reason": recorded.get("reason"),
        "original_rounds": rounds,
        "source_record": source_record,
    }


def source_reference(basis, source_dir, run_dir):
    reference = dict(basis["source_record"])
    original_path = (Path(source_dir) / "result.json").resolve()
    target_dir = Path(run_dir).resolve()
    relative = os.path.relpath(original_path, target_dir).replace(os.sep, "/")
    reference["result_path"] = relative
    return reference
