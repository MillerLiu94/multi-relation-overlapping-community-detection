"""Section 7 已封存較大合成計時脈絡與基準產物的驗收。"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import run_apriori_pruning as baseline_entry
from _locations import APRIORI_PRUNING_RUNS

REPO = Path(__file__).resolve().parents[2]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _resolve(path_text):
    path = Path(path_text)
    return path.resolve() if path.is_absolute() else (REPO / path).resolve()


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _benchmark_runs():
    runs = []
    for manifest_path in APRIORI_PRUNING_RUNS.glob("*/manifest.json"):
        if not (manifest_path.parent / "selection.json").is_file():
            continue
        manifest = _read(manifest_path)
        if isinstance(manifest.get("benchmark_selection"), dict):
            runs.append(manifest_path.parent)
    return sorted(runs, key=lambda path: path.name)


@pytest.fixture(scope="module")
def frozen_artifact():
    runs = _benchmark_runs()
    assert len(runs) == 1
    run_dir = runs[0]
    return {
        "run_dir": run_dir,
        "manifest": _read(run_dir / "manifest.json"),
        "selection": _read(run_dir / "selection.json"),
        "context": _read(run_dir / "context.json"),
        "result": _read(run_dir / "result.json"),
        "summary": (run_dir / "meeting-summary.md").read_text(encoding="utf-8"),
    }


def test_committed_benchmark_selection_and_context_are_fixed(frozen_artifact):
    run_dir = frozen_artifact["run_dir"]
    selection = frozen_artifact["selection"]
    context = frozen_artifact["context"]
    manifest = frozen_artifact["manifest"]
    selected = selection["selected"]
    assert selected["eligible"] is True and selected["rank"] == 1
    assert selected["metrics"]["people"] > 6
    assert selected["metrics"]["pruned_branches"] > 0
    assert selected["metrics"]["candidate_count"] > 0
    assert len(selection["candidates"]) >= 2
    assert selection["criteria"]["selection_completed_before_baseline"] is True
    assert context["data_version"] == selected["data_version"]
    assert context["benchmark"]["selected_key"] == selected["key"]
    assert context["benchmark"]["selection_record"]["sha256"] == _sha(
        run_dir / "selection.json")
    baseline = context["formal_e5_baseline"]
    assert baseline["source_turtle"]["sha256"] == context["data_version"]
    assert baseline["source_turtle"]["sha256"] == _sha(
        _resolve(baseline["source_turtle"]["path"]))
    assert baseline["source_metadata"]["sha256"] == _sha(
        _resolve(baseline["source_metadata"]["path"]))
    assert baseline["record"]["sha256"] == _sha(
        _resolve(baseline["record"]["path"]))
    assert baseline["selection"]["sha256"] == _sha(
        run_dir / "selection.json")
    assert manifest["benchmark_selection"]["selected_key"] == selected["key"]
    assert manifest["context"]["sha256"] == _sha(run_dir / "context.json")
    assert _resolve(
        manifest["rerun_command"].split("--context ", 1)[1].strip('"')
    ) == run_dir / "context.json"
    matrix = context["matrix"]
    assert len(matrix["people"]) == selected["metrics"]["people"]
    assert len(matrix["columns"]) == selected["metrics"]["columns"]
    assert all(len(row) == len(matrix["columns"]) for row in matrix["values"])
    assert len(matrix["relation_attributes"]) == selected["metrics"][
        "relation_attributes"]
    assert len(context["distance"]["people"]) == len(matrix["people"])
    assert context["distance"]["minimum_size"] == 3
    assert context["distance"]["threshold"] == 0.5
    assert context["settings"]["enumerator_version"]
    assert "source_stage" in context["source"]


def test_committed_benchmark_baseline_is_verifiable(frozen_artifact):
    result = frozen_artifact["result"]
    context = frozen_artifact["context"]
    threshold = context["distance"]["minimum_size"]
    assert result["acceptance"]["passed"] is True
    assert result["pruning_comparison"]["passed"] is True
    assert result["formal_e5_comparison"]["passed"] is True
    checks = result["acceptance"]["checks"]
    assert checks["benchmark_candidates_nonempty"] is True
    assert checks["benchmark_low_support_closed_concept_present"] is True
    assert checks["benchmark_prunable_branches_present"] is True
    assert checks["benchmark_selection_conditions_hold"] is True
    assert result["candidate_selection"]["candidates"]
    concepts = result["enumeration"]["concepts"]
    assert any(len(row["extent"]) < threshold for row in concepts)
    assert any(0 < len(row["extent"]) < threshold for row in concepts)
    pruned = result["pruning_comparison"]["groups"]["pruned"]["enumeration"]
    assert pruned["counts"]["pruned_branches"] > 0
    assert len(pruned["pruning_records"]) == pruned["counts"]["pruned_branches"]
    assert "較大合成計時脈絡未剪枝基準" in frozen_artifact["summary"]
    assert "於基準執行與計時前完成" in frozen_artifact["summary"]


def test_committed_benchmark_context_reruns_with_unpruned_entry(
        frozen_artifact, tmp_path):
    run_dir = frozen_artifact["run_dir"]
    info = baseline_entry.rerun(
        run_dir / "context.json", output_root=tmp_path, run_id="artifact-rerun")
    result = info["result"]
    assert result["acceptance"]["passed"] is True
    assert result["rerun_comparison"]["passed"] is True
    assert result["pruning_comparison"]["passed"] is True
    assert result["candidate_selection"]["candidates"]
    source = frozen_artifact["result"]
    assert len(result["enumeration"]["concepts"]) == len(
        source["enumeration"]["concepts"])
    assert len(result["clustering_result"]["communities"]) == len(
        source["clustering_result"]["communities"])
    assert sorted(result["clustering_result"]["overlapping_members"]) == sorted(
        source["clustering_result"]["overlapping_members"])
