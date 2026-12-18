"""輪次對照研究腳本的 JSON、會議摘要與驗收清單契約。"""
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
    "threeContextSameMembers",
)
CASE_LABELS = {
    "twoCategoryConvergence": "兩類別收斂案例（選課雙向）",
    "threeContextFixedPoint": "三類別收斂案例（輪數上限 5）",
    "threeContextLimitFour": "三類別案例（輪數上限 4，未達固定點）",
    "threeContextMembershipOffRounds": "三類別案例（關閉社團成員兩方向，多輪）",
    "threeContextSameMembers": "三類別案例（成員相同但新增來源別名）",
}


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _names(uris):
    return tuple(sorted(uri.rsplit("/", 1)[-1] for uri in uris))


def _section(summary, label):
    return summary.split(f"## {label}", 1)[1].split("\n## ", 1)[0]


@pytest.fixture(scope="module")
def saved_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("three-context-round-comparison-artifacts")
    info = script.run(output_root=root, run_id="three-context-comparison-run")
    return Path(info["run_dir"]), info


def test_saved_round_cases_expose_comparison_and_acceptance(saved_run):
    run_dir, _ = saved_run
    result = _read(run_dir / "result.json")
    checks = result["acceptance"]["checks"]
    for key in ROUND_CASES:
        case = result["cases"][key]
        comparison = case["result"]["round_comparison"]
        assert comparison["basis"]["minimum_size"] == case["minimum_size"]
        assert checks[f"{key}_round_comparison_basis_sides_and_status"] is True
    assert checks["fixed_point_comparison_added_pqr"] is True
    assert checks["limit_four_comparison_not_comparable_with_round_diagnostics"] is True
    assert checks["same_members_comparison_reports_evidence_changes"] is True
    assert checks["membership_off_comparison_unchanged_empty"] is True
    fixed = result["cases"]["threeContextFixedPoint"]["result"]["round_comparison"]
    assert fixed["status"] == "comparable"
    assert fixed["status_label"] == "可比較"
    assert fixed["round1"]["candidate_label"] == "一輪對照候選"
    assert fixed["fixed_point"]["status_label"] == "已達固定點"
    assert fixed["fixed_point"]["candidate_label"] == "固定點候選"
    assert set(fixed["round1"]["lattices"]) == {
        "people", "courses", "communities"}
    assert set(fixed["fixed_point"]["lattices"]) == {
        "people", "courses", "communities"}
    assert fixed["round1"]["sources"]["aliases"]
    assert fixed["fixed_point"]["sources"]["aliases"]
    assert [_names(item["people"]) for item in fixed["candidates"]["added"]] == [
        ("P", "Q", "R")]
    limit = result["cases"]["threeContextLimitFour"]["result"]
    comparison = limit["round_comparison"]
    assert comparison["status_label"] == "不可比較"
    assert comparison["fixed_point"]["status_label"] == "未達固定點"
    assert comparison["candidates"]["status_label"] == "不可比較"
    assert comparison["round1"]["candidates"] == limit["round1"]["candidates"] == []
    assert [row["round"] for row in comparison["diagnostics"]["rounds"]] == [
        1, 2, 3, 4]
    same = result["cases"]["threeContextSameMembers"]
    assert same["minimum_size"] == 3
    entry = next(
        item for item in same["result"]["round_comparison"]["candidates"][
            "same_members"]
        if _names(item["people"]) == ("P", "Q", "R"))
    assert entry["members_same"] is True
    assert entry["evidence_changed"] is True
    assert isinstance(entry["intent"]["added"], list)
    assert entry["source_aliases"]["added"]
    assert any(
        change["changed"] and change["added"]
        for change in entry["supporting_pairs_by_alias"].values())


def test_meeting_summary_matches_comparison_status_and_evidence(saved_run):
    run_dir, info = saved_run
    summary = (run_dir / "meeting-summary.md").read_text(encoding="utf-8")
    result = info["result"]
    for key in ROUND_CASES:
        section = _section(summary, CASE_LABELS[key])
        comparison = result["cases"][key]["result"]["round_comparison"]
        diff = comparison["candidates"]
        assert "### 第 1 輪與固定點對照" in section
        assert f"對照狀態：{comparison['status_label']}" in section
        assert f"候選差異：{diff['status_label']}" in section
        if comparison["comparable"]:
            assert f"固定點概念格（第 {comparison['fixed_point']['round']} 輪）" in section
        else:
            assert "固定點概念格：未達固定點" in section
    fixed = _section(summary, CASE_LABELS["threeContextFixedPoint"])
    assert "新增候選：P／Q／R" in fixed
    assert "消失候選：無" in fixed
    limit = _section(summary, CASE_LABELS["threeContextLimitFour"])
    assert "固定點一側：未達固定點" in limit
    assert "第 1 輪候選保留：空" in limit
    assert "完成各輪診斷：第 1 至 4 輪" in limit
    same = _section(summary, CASE_LABELS["threeContextSameMembers"])
    assert "成員相同候選 P／Q／R（成員相同：是；證據改變：是）" in same
    assert "內涵變化" in same
    assert "來源別名變化" in same
    assert "支持配對變化（依別名）" in same
