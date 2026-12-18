"""依原紀錄取回固定輸入設定並提高輪數上限重跑的引擎驗收。"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import run_three_context_snapshot as snapshot_script
import run_three_context_rerun as rerun_script
import three_context_rerun_record as record


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _short(uris):
    return tuple(sorted(uri.rsplit("/", 1)[-1] for uri in uris))


@pytest.fixture(scope="module")
def source_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("rerun-source")
    info = snapshot_script.run(output_root=root, run_id="rerun-source-run")
    run_dir = Path(info["run_dir"])
    return run_dir, info, _read(run_dir / "result.json")


def test_extract_record_basis_retrieves_inputs_settings_and_source(source_run):
    run_dir, _, result = source_run
    case = result["cases"]["threeContextLimitFour"]
    recorded = case["result"]
    basis = record.extract_record_basis(run_dir, "threeContextLimitFour")
    for field in ("dataset_id", "data_version", "objects", "formal_contexts",
                  "initial_lattices", "initial_lattice_id", "inference_source",
                  "selected_directions", "pair_versions", "diagnostics", "reason",
                  "candidate_rule", "scaling_rule"):
        assert basis[field] == recorded[field]
    assert basis["selection"] == case["selection"]
    assert basis["minimum_size"] == case["minimum_size"] == 3
    assert basis["max_rounds"] == case["max_rounds"] == 4
    assert basis["status"] == "limit_reached"
    assert basis["label"] == case["label"]
    assert basis["inputs"] == case["inputs"]
    reference = basis["source_record"]
    assert reference["run_id"] == "rerun-source-run"
    assert reference["case"] == "threeContextLimitFour"
    assert reference["result_sha256"] == hashlib.sha256(
        (run_dir / "result.json").read_bytes()).hexdigest()
    assert reference["max_rounds"] == 4
    assert reference["status"] == "limit_reached"
    assert [row["round"] for row in reference["rounds"]] == [1, 2, 3, 4]
    assert reference["rounds"][0]["pointer"] == (
        "/cases/threeContextLimitFour/result/rounds/0")


def test_record_basis_rejects_converged_case_and_tampered_input(
        source_run, tmp_path):
    run_dir, _, result = source_run
    with pytest.raises(ValueError, match="未達固定點"):
        record.extract_record_basis(run_dir, "threeContextFixedPoint")
    copied = tmp_path / "tampered"
    shutil.copytree(run_dir, copied)
    handoff = copied / result["cases"]["threeContextLimitFour"][
        "inputs"]["handoff"]["path"]
    handoff.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="交接"):
        record.extract_record_basis(copied, "threeContextLimitFour")


def test_rerun_record_recomputes_from_round_zero_and_links_original(
        source_run, tmp_path):
    run_dir, _, source_result = source_run
    original_case = source_result["cases"]["threeContextLimitFour"]
    original_result = original_case["result"]
    before = hashlib.sha256((run_dir / "result.json").read_bytes()).hexdigest()
    info = rerun_script.rerun_record(
        run_dir, "threeContextLimitFour", 5,
        output_root=tmp_path, run_id="rerun-five")
    new_dir = Path(info["run_dir"])
    result_doc = info["result"]
    case = result_doc["cases"]["threeContextLimitFour"]
    result = case["result"]
    assert new_dir != run_dir and new_dir.name == "rerun-five"
    checks = result_doc["acceptance"]["checks"]
    assert result_doc["acceptance"]["passed"] is True
    assert checks["new_record_outcome_matches_limit_or_fixed_point"] is True
    assert (
        "new_record_reaches_expected_fixed_point_with_unique_candidates"
        not in checks)
    for field in ("dataset_id", "data_version", "objects", "formal_contexts",
                  "initial_lattices", "initial_lattice_id", "inference_source",
                  "selected_directions", "pair_versions", "diagnostics",
                  "minimum_size", "candidate_rule", "scaling_rule"):
        assert result[field] == original_result[field]
    assert result["max_rounds"] == 5
    assert result["rounds_executed"] == 5 and len(result["rounds"]) == 5
    assert result["status"] == "fixed_point"
    assert result["fixed_point_reached"] is True
    assert result["fixed_point_round"] == 5
    assert result["rounds"][0]["input_round"] == 0
    assert result["rounds"][0]["input_lattice_versions"] == {
        category: lattice["version"]
        for category, lattice in result["initial_lattices"].items()}
    assert result["rounds"][:4] == original_result["rounds"]
    assert len(result["candidates"]) == 1
    candidate = result["candidates"][0]
    assert _short(candidate["extent"]) == ("P", "Q", "R")
    assert candidate["candidate_label"] == "固定點候選"
    reference = result_doc["source_record"]
    original_path = (new_dir / reference["result_path"]).resolve()
    assert original_path == (run_dir / "result.json").resolve()
    assert hashlib.sha256(original_path.read_bytes()).hexdigest() == (
        reference["result_sha256"])
    assert before == reference["result_sha256"]
    loaded = _read(original_path)
    original_loaded = loaded["cases"][reference["case"]]["result"]
    assert original_loaded["status"] == "limit_reached"
    assert original_loaded["max_rounds"] == 4
    assert len(original_loaded["rounds"]) == 4
    resolved_rounds = []
    for row in reference["rounds"]:
        parts = row["pointer"].strip("/").split("/")
        value = loaded
        for part in parts:
            value = value[int(part)] if part.isdigit() else value[part]
        resolved_rounds.append(value)
    assert resolved_rounds == original_loaded["rounds"]
    assert [row["round"] for row in resolved_rounds] == [1, 2, 3, 4]
    for kind in ("turtle", "metadata", "handoff"):
        record_item = case["inputs"][kind]
        assert record_item == original_case["inputs"][kind]
        saved = new_dir / record_item["path"]
        assert hashlib.sha256(saved.read_bytes()).hexdigest() == record_item["sha256"]


def test_rerun_record_validates_new_limit(source_run, tmp_path):
    run_dir, _, _ = source_run
    with pytest.raises(ValueError, match="大於"):
        rerun_script.rerun_record(
            run_dir, "threeContextLimitFour", 4,
            output_root=tmp_path, run_id="not-higher")


def test_generic_rerun_accepts_other_still_limit_reached_records(
        source_run, tmp_path):
    from app.relationship_analysis.multi_context import run_rounds
    from three_context_run_support import settings_case, write_json
    run_dir, _, source_doc = source_run
    basis = record.extract_record_basis(run_dir, "threeContextLimitFour")
    snapshot = {
        "dataset_id": basis["dataset_id"], "data_version": basis["data_version"],
        "inference_source": basis["inference_source"],
        "objects": basis["objects"], "contexts": basis["formal_contexts"],
        "initial_lattices": basis["initial_lattices"],
        "initial_lattice_id": basis["initial_lattice_id"],
    }
    lower = run_rounds(
        snapshot, record.load_handoff(basis, run_dir), basis["selection"],
        minimum_size=basis["minimum_size"], max_rounds=3)
    case = {**source_doc["cases"]["threeContextLimitFour"],
            "max_rounds": 3, "result": lower}
    lower_dir = tmp_path / "lower-source"
    shutil.copytree(run_dir, lower_dir)
    write_json(lower_dir / "result.json", {
        **source_doc, "cases": {"threeContextLimitFour": case}})
    settings = _read(run_dir / "settings.json")
    settings["cases"]["threeContextLimitFour"] = settings_case(case)
    write_json(lower_dir / "settings.json", settings)
    info = rerun_script.rerun_record(
        lower_dir, "threeContextLimitFour", 4,
        output_root=tmp_path, run_id="rerun-still-limit")
    result = info["result"]["cases"]["threeContextLimitFour"]["result"]
    assert result["status"] == "limit_reached"
    assert result["max_rounds"] == 4 and len(result["rounds"]) == 4
    checks = info["result"]["acceptance"]["checks"]
    assert checks["new_record_outcome_matches_limit_or_fixed_point"] is True
    assert (
        "new_record_reaches_expected_fixed_point_with_unique_candidates"
        not in checks)
