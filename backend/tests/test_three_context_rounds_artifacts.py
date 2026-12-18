"""三類別多輪與兩類別收斂研究腳本的輸入、設定、結果與摘要契約。"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import run_three_context_snapshot as script

ROUND_CASES = (
    "twoCategoryConvergence", "threeContextFixedPoint",
    "threeContextLimitFour", "threeContextMembershipOffRounds",
)


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def saved_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("three-context-rounds-artifacts")
    info = script.run(output_root=root, run_id="three-context-rounds-run")
    return Path(info["run_dir"]), info


def test_round_cases_save_status_round_limit_inputs_settings_and_manifest(saved_run):
    run_dir, info = saved_run
    result = _read(run_dir / "result.json")
    settings = _read(run_dir / "settings.json")
    manifest = _read(run_dir / "manifest.json")
    assert result["acceptance"]["passed"] is True
    assert manifest["acceptance_passed"] is True
    assert set(settings["cases"]) == set(result["cases"])
    assert set(manifest["cases"]) == set(result["cases"])
    expected = {
        "twoCategoryConvergence": ("fixed_point", 4, 4),
        "threeContextFixedPoint": ("fixed_point", 5, 5),
        "threeContextLimitFour": ("limit_reached", 4, None),
        "threeContextMembershipOffRounds": ("fixed_point", 5, 3),
    }
    for key in ROUND_CASES:
        case = result["cases"][key]
        case_result = case["result"]
        actual_settings = settings["cases"][key]
        actual_manifest = manifest["cases"][key]
        status, max_rounds, fixed_round = expected[key]
        assert case_result["status"] == status
        assert case["max_rounds"] == case_result["max_rounds"] == max_rounds
        assert actual_settings["max_rounds"] == max_rounds
        assert actual_settings["status"] == case_result["status"]
        assert actual_settings["inputs"] == case["inputs"]
        assert actual_manifest["max_rounds"] == max_rounds
        assert actual_manifest["status"] == status
        assert actual_manifest["fixed_point_round"] == fixed_round
        if key == "threeContextLimitFour":
            assert case_result["status_label"] == "未達固定點"
            assert case_result["fixed_point"]["round"] is None
            assert case_result["candidates"] == []
            assert case_result["round1"]["candidates"] == []
        for kind in ("turtle", "metadata", "handoff"):
            record = case["inputs"][kind]
            path = run_dir / record["path"]
            assert path.is_file()
            assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]
        turtle = run_dir / case["inputs"]["turtle"]["path"]
        assert hashlib.sha256(turtle.read_bytes()).hexdigest() == case["data_version"]


def test_two_category_and_three_context_inputs_and_round_limits_are_distinct(saved_run):
    run_dir, info = saved_run
    result = info["result"]
    two = result["cases"]["twoCategoryConvergence"]
    fixed = result["cases"]["threeContextFixedPoint"]
    limit = result["cases"]["threeContextLimitFour"]
    assert two["dataset_id"] == "twoCategoryRca"
    assert fixed["dataset_id"] == limit["dataset_id"] == "threeContextRca"
    assert two["inputs"]["turtle"]["path"] == "inputs/twoCategoryRca.ttl"
    assert fixed["inputs"]["turtle"] == limit["inputs"]["turtle"]
    assert fixed["inputs"]["handoff"] == limit["inputs"]["handoff"]
    assert fixed["inputs"]["handoff"] != two["inputs"]["handoff"]
    two_ttl = (run_dir / two["inputs"]["turtle"]["path"]).read_text(encoding="utf-8")
    assert "rca-two" in two_ttl and "p1" in two_ttl and "c1" in two_ttl
    two_handoff = _read(run_dir / two["inputs"]["handoff"]["path"])
    assert "membership" not in two_handoff["relations"]
    assert "pairs" in two_handoff["relations"]["enrollment"]["forward"]
    probe = result["acceptance"]["checks"][
        "two_category_fifth_probe_same_columns_and_lattices"]
    assert probe is True
    assert result["acceptance"]["checks"][
        "round2_communities_x_original_and_relation_separate"] is True
    assert result["acceptance"]["checks"][
        "same_extent_changed_intent_locates_round_concept"] is True
    assert result["acceptance"]["checks"][
        "members_retrieve_course_and_club_support_pairs"] is True


def test_meeting_summary_reports_round_limits_fixed_points_candidates_and_probe(saved_run):
    run_dir, _ = saved_run
    summary = (run_dir / "meeting-summary.md").read_text(encoding="utf-8")
    for text in (
            "多輪同步縮放、固定點與輪數上限", "兩類別收斂案例",
            "第 4 輪", "第 5 輪", "第 5 輪驗收探測", "欄位與概念格與第 4 輪相同：是",
            "固定點：未達固定點", "固定點候選：P／Q／R",
            "P：P–A、P–X", "Q：Q–B、Q–X", "R：R–B、R–Y",
            "membership:forward→社團[X／Y]", "輪數上限 `4`", "輪數上限 `5`",
            "固定點候選：無", "排除診斷"):
        assert text in summary
    assert summary.count("第 5 輪驗收探測") == 1
    limit_section = summary.split(
        "## 三類別案例（輪數上限 4，未達固定點）", 1)[1].split("\n## ", 1)[0]
    assert "第 5 輪驗收探測" not in limit_section
    two_section = summary.split("## 兩類別收斂案例（選課雙向）", 1)[1].split(
        "\n## ", 1)[0]
    assert "第 5 輪驗收探測" in two_section
    assert "threeContextLimitFour" and "twoCategoryRca.ttl" in summary


def test_each_execution_keeps_independent_round_artifacts(tmp_path):
    first = script.run(output_root=tmp_path)
    second = script.run(output_root=tmp_path)
    assert first["run_id"] != second["run_id"]
    first_dir, second_dir = Path(first["run_dir"]), Path(second["run_dir"])
    assert first_dir != second_dir
    for directory, info in ((first_dir, first), (second_dir, second)):
        settings = _read(directory / "settings.json")
        result = _read(directory / "result.json")
        assert settings["run_id"] == result["run_id"] == info["run_id"]
        assert result["acceptance"]["passed"] is True
        assert (directory / "inputs" / "twoCategoryRca.ttl").is_file()
        assert (directory / "inputs" / "handoff-twoCategory-sparse.json").is_file()
        assert (directory / "meeting-summary.md").is_file()
        assert _read(directory / "manifest.json")["run_id"] == info["run_id"]
