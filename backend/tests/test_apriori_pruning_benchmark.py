"""Section 7 較大合成計時脈絡的選定、封存與未剪枝基準驗收。"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import run_apriori_pruning_benchmark as script

REPO = Path(__file__).resolve().parents[2]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _resolve(path_text):
    path = Path(path_text)
    return path.resolve() if path.is_absolute() else (REPO / path).resolve()


@pytest.fixture(scope="module")
def benchmark_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("apriori-benchmark")
    info = script.run(output_root=root, run_id="benchmark-run")
    run_dir = Path(info["run_dir"])
    assert run_dir == root / "benchmark-run"
    return {
        "root": root, "run_dir": run_dir, "info": info,
        "selection": json.loads((run_dir / "selection.json").read_text(encoding="utf-8")),
        "context": json.loads((run_dir / "context.json").read_text(encoding="utf-8")),
        "result": json.loads((run_dir / "result.json").read_text(encoding="utf-8")),
        "manifest": json.loads((run_dir / "manifest.json").read_text(encoding="utf-8")),
        "settings": json.loads((run_dir / "settings.json").read_text(encoding="utf-8")),
        "summary": (run_dir / "meeting-summary.md").read_text(encoding="utf-8"),
    }


def test_selection_record_fixes_version_and_conditions_before_baseline(benchmark_run):
    selection = benchmark_run["selection"]
    criteria = selection["criteria"]
    assert criteria["requires_larger_than_six_people"] is True
    assert criteria["requires_prunable_branches"] is True
    assert criteria["requires_nonempty_candidates"] is True
    assert len(selection["candidates"]) >= 2
    eligible = [row for row in selection["candidates"] if row["eligible"]]
    assert eligible
    for row in selection["candidates"]:
        metrics = row["metrics"]
        assert row["config"]["seed"] >= 0
        assert metrics["people"] > 6
        assert len(row["data_version"]) == 64
    selected = selection["selected"]
    assert selected["eligible"] is True
    assert selected["rank"] == 1
    assert selected["metrics"]["people"] > 6
    assert selected["metrics"]["matrix_cells"] > 6 * 25
    assert selected["metrics"]["pruned_branches"] > 0
    assert selected["metrics"]["candidate_count"] > 0
    ranking = tuple(selected["metrics"][key] for key in criteria["ranking"])
    assert ranking == max(
        tuple(row["metrics"][key] for key in criteria["ranking"])
        for row in eligible)
    assert selected["ranked_before_baseline"] is True
    assert benchmark_run["context"]["data_version"] == selected["data_version"]
    assert benchmark_run["context"]["benchmark"]["selected_key"] == selected["key"]


def test_frozen_context_archives_ordered_matrix_attributes_evidence_and_distance(benchmark_run):
    context = benchmark_run["context"]
    matrix, distance = context["matrix"], context["distance"]
    selected = benchmark_run["selection"]["selected"]
    assert context["dataset_id"] == script.DATASET_ID
    assert len(matrix["people"]) == selected["metrics"]["people"] > 6
    assert len(matrix["columns"]) == selected["metrics"]["columns"] > 25
    assert len(matrix["values"]) == len(matrix["people"])
    assert all(len(row) == len(matrix["columns"]) for row in matrix["values"])
    original = matrix["original_attributes"]
    assert matrix["columns"][:len(original["columns"])] == original["columns"]
    assert set(original["by_person"]) == set(matrix["people"])
    relation_attributes = matrix["relation_attributes"]
    assert len(relation_attributes) == len(matrix["columns"]) - len(original["columns"])
    for attribute in relation_attributes:
        assert attribute["id"] in matrix["columns"]
        assert isinstance(attribute["supporting_pairs"], list)
        assert isinstance(attribute["supporting_pairs_by_person"], dict)
        if attribute["objects"]:
            assert attribute["supporting_pairs"]
            assert attribute["supporting_pairs_by_person"]
    assert set(distance["people"]) == set(matrix["people"])
    assert len(distance["matrix"]) == len(distance["people"])
    assert all(len(row) == len(distance["people"]) for row in distance["matrix"])
    assert distance["threshold"] == 0.5
    assert distance["minimum_size"] == context["settings"]["support_threshold"] == 3
    assert context["settings"]["pruning"] == {"enabled": False, "position": "none"}
    assert context["source"]["scaling_rule"] == "one_round_existential"
    assert context["source"]["rca_rounds"] == 1
    assert "source_stage" in context["source"]
    baseline = context["formal_e5_baseline"]
    assert baseline["source_turtle"]["sha256"] == context["data_version"]
    assert _resolve(baseline["record"]["path"]).is_file()
    assert _sha(_resolve(baseline["record"]["path"])) == baseline["record"]["sha256"]
    assert _resolve(baseline["selection"]["path"]) == benchmark_run["run_dir"] / "selection.json"
    assert benchmark_run["info"]["selection_path"] == str(benchmark_run["run_dir"] / "selection.json")


def test_unpruned_baseline_is_verifiable_and_has_candidates_and_low_support_concept(benchmark_run):
    result, context = benchmark_run["result"], benchmark_run["context"]
    threshold = context["distance"]["minimum_size"]
    assert result["acceptance"]["passed"] is True
    assert result["formal_e5_comparison"]["passed"] is True
    assert result["pruning_comparison"]["passed"] is True
    concepts = result["enumeration"]["concepts"]
    candidates = result["candidate_selection"]["candidates"]
    assert concepts and candidates
    assert len(result["enumeration"]["counts"]) == 3
    low_support = [row for row in concepts if len(row["extent"]) < threshold]
    assert low_support
    assert any(0 < len(row["extent"]) < threshold for row in low_support)
    pruned = result["pruning_comparison"]["groups"]["pruned"]
    assert pruned["enumeration"]["counts"]["pruned_branches"] > 0
    assert pruned["enumeration"]["pruning_records"]
    assert result["clustering_result"]["communities"]
    overlap = set(result["clustering_result"]["overlapping_members"])
    assert overlap
    assert overlap == {
        person for community in result["clustering_result"]["communities"]
        for person in community["people"]
        if sum(person in other["people"]
               for other in result["clustering_result"]["communities"]) > 1}
    assert benchmark_run["manifest"]["benchmark_selection"]["selected_key"] == (
        benchmark_run["selection"]["selected"]["key"])
    assert "--context" in benchmark_run["manifest"]["rerun_command"]
    assert "較大合成計時脈絡" in benchmark_run["summary"]
    assert benchmark_run["settings"]["context_file"]["sha256"] == _sha(
        benchmark_run["run_dir"] / "context.json")
