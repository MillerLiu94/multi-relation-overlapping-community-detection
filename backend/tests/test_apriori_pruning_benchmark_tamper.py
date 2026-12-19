"""Section 7 較大合成計時脈絡驗收對缺檔與自報資料的拒絕測試。"""
import copy
import hashlib
import json
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
from _locations import APRIORI_PRUNING_RUNS
from concept_pruning_report import acceptance_checks


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def saved_benchmark():
    runs = []
    for manifest_path in APRIORI_PRUNING_RUNS.glob("*/manifest.json"):
        run_dir = manifest_path.parent
        if not (run_dir / "selection.json").is_file():
            continue
        if isinstance(_read(manifest_path).get("benchmark_selection"), dict):
            runs.append(run_dir)
    assert len(runs) == 1
    run_dir = runs[0]
    return {
        "run_dir": run_dir,
        "context": _read(run_dir / "context.json"),
        "selection": _read(run_dir / "selection.json"),
        "result": _read(run_dir / "result.json"),
    }


def _accept(context, result):
    return acceptance_checks(
        context, result, pruning_comparison=result["pruning_comparison"])


def test_acceptance_rejects_missing_selection_record(saved_benchmark, tmp_path):
    context = copy.deepcopy(saved_benchmark["context"])
    context["benchmark"]["selection_record"]["path"] = str(
        tmp_path / "missing-selection.json")
    acceptance = _accept(context, saved_benchmark["result"])
    assert acceptance["checks"]["benchmark_selection_recorded"] is False
    assert acceptance["passed"] is False


def test_acceptance_rejects_nonclosed_low_support_and_empty_candidate_people(
        saved_benchmark):
    context = saved_benchmark["context"]
    column = context["matrix"]["columns"][0]
    tampered = {
        "enumeration": {
            "concepts": [{"id": 0, "extent": [], "intent": [column]}],
        },
        "candidate_selection": {
            "candidates": [{
                "concept_id": 0, "people": [], "extent": [],
                "intent": [], "relation_attributes": [],
                "initial_concepts": [], "supporting_pairs": [],
            }],
        },
        "clustering_result": {"communities": [], "overlapping_members": []},
    }
    acceptance = acceptance_checks(context, tampered)
    assert acceptance["checks"]["benchmark_candidates_nonempty"] is False
    assert acceptance["checks"][
        "benchmark_low_support_closed_concept_present"] is False
    assert acceptance["passed"] is False


def test_acceptance_rejects_self_reported_selection_metrics_and_rank(
        saved_benchmark, tmp_path):
    tampered_selection = copy.deepcopy(saved_benchmark["selection"])
    tampered_selection["selected"]["rank"] = 2
    selection_path = tmp_path / "selection.json"
    _write(selection_path, tampered_selection)
    context = copy.deepcopy(saved_benchmark["context"])
    context["benchmark"]["selection_record"] = {
        "path": str(selection_path), "sha256": _sha(selection_path),
    }
    acceptance = _accept(context, saved_benchmark["result"])
    assert acceptance["checks"][
        "benchmark_selection_ranking_recomputed"] is False
    assert acceptance["passed"] is False

    metrics_context = copy.deepcopy(saved_benchmark["context"])
    metrics_context["benchmark"]["metrics"]["retained_concepts"] = 999
    acceptance = _accept(metrics_context, saved_benchmark["result"])
    assert acceptance["checks"][
        "benchmark_selection_metrics_match_results"] is False
    assert acceptance["passed"] is False
