"""提高輪數上限重跑研究腳本的紀錄、設定、摘要與驗收契約。"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import run_three_context_rerun as script

CHECK_KEYS = (
    "retrieved_fixed_inputs_and_inference_equal",
    "retrieved_directions_versions_and_coverage_equal",
    "selection_minimum_size_and_candidate_rule_preserved",
    "only_max_rounds_adjusted",
    "rerun_recomputed_from_round_zero",
    "new_record_outcome_matches_limit_or_fixed_point",
    "new_record_reaches_expected_fixed_point_with_unique_candidates",
    "source_reference_resolves_and_original_record_intact",
)


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _section(summary, heading):
    return summary.split(f"## {heading}", 1)[1].split("\n## ", 1)[0]


@pytest.fixture(scope="module")
def saved_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("three-context-rerun-artifacts")
    info = script.run(output_root=root, run_id="three-context-rerun-run")
    run_dir = Path(info["run_dir"])
    source_dir = Path(info["source_run_dir"])
    return run_dir, source_dir, info


def test_run_saves_independent_source_and_rerun_records(saved_run):
    run_dir, source_dir, info = saved_run
    result = _read(run_dir / "result.json")
    manifest = _read(run_dir / "manifest.json")
    source_result = _read(source_dir / "result.json")
    source_case = source_result["cases"]["threeContextLimitFour"]
    rerun_case = result["cases"]["threeContextLimitFour"]
    assert source_dir != run_dir and run_dir.name == "three-context-rerun-run"
    assert result["run_id"] == manifest["run_id"] == info["run_id"] == (
        "three-context-rerun-run")
    assert result["acceptance"]["passed"] is True
    assert manifest["acceptance_passed"] is True
    for key in CHECK_KEYS:
        assert result["acceptance"]["checks"][key] is True
    reference = result["source_record"]
    assert reference["run_id"] == source_result["run_id"]
    assert reference["case"] == "threeContextLimitFour"
    assert reference["max_rounds"] == 4
    assert reference["status"] == "limit_reached"
    assert (run_dir / reference["result_path"]).resolve() == (
        source_dir / "result.json").resolve()
    assert hashlib.sha256((source_dir / "result.json").read_bytes()).hexdigest() == (
        reference["result_sha256"])
    assert source_case["max_rounds"] == source_case["result"]["max_rounds"] == 4
    assert source_case["result"]["status"] == "limit_reached"
    assert len(source_case["result"]["rounds"]) == 4
    assert manifest["source_record"] == reference
    assert rerun_case["result"]["max_rounds"] == 5
    assert rerun_case["result"]["status"] == "fixed_point"
    assert rerun_case["result"]["fixed_point_round"] == 5


def test_rerun_settings_manifest_and_round_diagnostics(saved_run):
    run_dir, source_dir, _ = saved_run
    result = _read(run_dir / "result.json")
    settings = _read(run_dir / "settings.json")
    manifest = _read(run_dir / "manifest.json")
    source_case = _read(source_dir / "result.json")["cases"][
        "threeContextLimitFour"]
    case = result["cases"]["threeContextLimitFour"]
    case_result = case["result"]
    actual = settings["cases"]["threeContextLimitFour"]
    assert settings["run_id"] == result["run_id"]
    assert settings["script"] == "backend/experiments/run_three_context_rerun.py"
    assert settings["source_record"] == result["source_record"]
    assert actual["max_rounds"] == 5
    assert actual["selection"] == source_case["selection"]
    assert actual["minimum_size"] == source_case["minimum_size"]
    assert actual["candidate_rule"] == source_case["result"]["candidate_rule"]
    assert actual["status"] == "fixed_point"
    assert actual["status_label"] == "已達固定點"
    assert actual["rounds_executed"] == 5
    assert actual["fixed_point_round"] == 5
    assert actual["inputs"] == case["inputs"]
    assert actual["selected_directions"] == source_case["result"]["selected_directions"]
    assert actual["pair_versions"] == source_case["result"]["pair_versions"]
    assert manifest["cases"]["threeContextLimitFour"]["max_rounds"] == 5
    assert manifest["cases"]["threeContextLimitFour"]["fixed_point_round"] == 5
    assert manifest["inputs"]["threeContextLimitFour"] == case["inputs"]
    for kind in ("turtle", "metadata", "handoff"):
        record_item = case["inputs"][kind]
        path = run_dir / record_item["path"]
        assert path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record_item["sha256"]
        assert record_item == source_case["inputs"][kind]
    assert len(case_result["rounds"]) == 5
    assert [row["round"] for row in case_result["rounds"]] == [1, 2, 3, 4, 5]
    for round_record in case_result["rounds"]:
        assert set(round_record["contexts"]) == {"people", "courses", "communities"}
        assert set(round_record["lattices"]) == {"people", "courses", "communities"}
        assert "comparison_with_previous" in round_record
        assert "fixed_point_detected" in round_record
        assert round_record["aliases"]
    assert case_result["rounds"][3]["fixed_point_detected"] is False
    assert case_result["rounds"][4]["fixed_point_detected"] is True


def test_meeting_summary_reports_retrieval_reference_and_rerun(saved_run):
    run_dir, _, _ = saved_run
    result = _read(run_dir / "result.json")
    summary = (run_dir / "meeting-summary.md").read_text(encoding="utf-8")
    reference = result["source_record"]
    assert "# 三類別 RCA 提高輪數上限重跑" in summary
    source = _section(summary, "原執行紀錄")
    for text in (reference["run_id"], "threeContextLimitFour", "未達固定點",
                 "`4`", "原第 1 至 4 輪", reference["result_path"],
                 "原輪數上限", "原診斷"):
        assert text in source
    retrieved = _section(summary, "取回的固定輸入與設定")
    for text in ("fixed_rdf_snapshot", "形式脈絡", "初始概念格",
                 "enrollment:forward", "membership:forward", "`complete`",
                 "intent_has_relation_attribute_and_minimum_size_and_below_population",
                 "最小群規模 `3`", "僅將最大輪數由 `4` 調整為 `5`"):
        assert text in retrieved
    rerun = _section(summary, "重跑結果")
    for text in ("從第 0 輪", "`5`", "已達固定點", "固定點輪次 `5`",
                 "唯一候選：P／Q／R", "固定點候選", "第 5 輪",
                 "原第 1 至 4 輪可查回", "相同：是"):
        assert text in rerun
