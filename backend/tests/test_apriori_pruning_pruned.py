"""Section 7 六人剪枝組的輸入、概念與剪枝紀錄驗收。"""
import json
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import run_apriori_pruning as script
from experiment_common import short_tuple

EXPECTED_PRUNED_EXTENTS = {
    ("A", "B", "C"), ("D", "E", "F"),
    ("C", "D", "E", "F"), ("A", "B", "C", "D", "E", "F"),
}


def _names(uris):
    return short_tuple(uris)


def _concept_keys(concepts):
    return {
        (tuple(sorted(row["extent"])), tuple(sorted(row["intent"])))
        for row in concepts
    }


def _matching_people(matrix, intent):
    positions = {name: index for index, name in enumerate(matrix["columns"])}
    return [
        uri for uri, row in zip(matrix["people"], matrix["values"])
        if all(row[positions[attribute]] for attribute in intent)
    ]


@pytest.fixture(scope="module")
def pruned_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("apriori-pruning-pruned")
    info = script.run(output_root=root, run_id="pruned-run")
    run_dir = Path(info["run_dir"])
    return {
        "root": root, "run_dir": run_dir, "info": info,
        "result": json.loads((run_dir / "result.json").read_text(encoding="utf-8")),
        "context": json.loads((run_dir / "context.json").read_text(encoding="utf-8")),
        "summary": (run_dir / "meeting-summary.md").read_text(encoding="utf-8"),
    }


def test_both_groups_share_archived_inputs_and_effective_settings(pruned_run):
    result, context = pruned_run["result"], pruned_run["context"]
    comparison = result["pruning_comparison"]
    groups = comparison["groups"]
    shared = comparison["shared"]
    assert shared["context_sha256"] == result["context"]["sha256"]
    assert shared["dataset_id"] == context["dataset_id"]
    assert shared["data_version"] == context["data_version"]
    assert shared["source_stage"] == context["source"]["source_stage"] is None
    assert shared["distance_threshold"] == context["distance"]["threshold"] == 0.5
    assert shared["minimum_size"] == shared["support_threshold"] == 3
    assert shared["clustering"]["algorithm_version"] == (
        context["distance"]["algorithm_version"])
    assert shared["clustering"]["candidate_clustering_version"] == (
        context["distance"]["candidate_clustering_version"])
    unpruned = groups["unpruned"]["settings"]
    pruned = groups["pruned"]["settings"]
    assert unpruned["pruning"] == {"enabled": False, "position": "none"}
    assert pruned["pruning"] == {
        "enabled": True, "position": "during_enumeration",
        "threshold": 3, "threshold_source": "minimum_size",
    }
    for field in (
        "enumerator_version", "candidate_rule", "scaling_rule", "rca_rounds",
        "minimum_size", "distance_threshold", "candidate_clustering_rule",
        "candidate_clustering_version",
    ):
        assert unpruned[field] == pruned[field] == context["settings"][field]


def test_pruned_retains_exact_threshold_concepts_and_branch_counts(pruned_run):
    groups = pruned_run["result"]["pruning_comparison"]["groups"]
    unpruned = groups["unpruned"]["enumeration"]
    pruned = groups["pruned"]["enumeration"]
    full = [row for row in unpruned["concepts"] if len(row["extent"]) >= 3]
    threshold_keys = _concept_keys(full)
    assert _concept_keys(pruned["concepts"]) == threshold_keys
    assert {_names(row["extent"]) for row in pruned["concepts"]} == EXPECTED_PRUNED_EXTENTS
    boundary = [row for row in unpruned["concepts"] if len(row["extent"]) == 3]
    assert {_names(row["extent"]) for row in boundary} == {("A", "B", "C"), ("D", "E", "F")}
    assert all(
        (tuple(sorted(row["extent"])), tuple(sorted(row["intent"])))
        in _concept_keys(pruned["concepts"])
        for row in boundary)
    assert unpruned["enumerator_version"] == pruned["enumerator_version"] == "close-by-one-v1"
    assert pruned["minimum_support"] == 3 and pruned["pruning_enabled"] is True
    assert unpruned["minimum_support"] is None and unpruned["pruning_enabled"] is False
    assert unpruned["counts"] == {
        "retained_concepts": 6, "visited_branches": 6, "pruned_branches": 0}
    assert pruned["counts"] == {
        "retained_concepts": 4, "visited_branches": 6, "pruned_branches": 2}


def test_pruning_records_recomputable_below_threshold_and_traceable(pruned_run):
    result, context = pruned_run["result"], pruned_run["context"]
    groups = result["pruning_comparison"]["groups"]
    unpruned = groups["unpruned"]["enumeration"]
    pruned = groups["pruned"]["enumeration"]
    records = pruned["pruning_records"]
    assert unpruned["pruning_records"] == []
    assert records and len(records) == pruned["counts"]["pruned_branches"]
    assert {_names(record["extent"]) for record in records} == {(), ("C",)}
    unpruned_by_id = {row["id"]: row for row in unpruned["concepts"]}
    for record in records:
        assert record["threshold"] == 3
        assert record["support"] < record["threshold"]
        assert record["reason"] == "support_below_threshold"
        recomputed = _matching_people(context["matrix"], record["intent"])
        assert _names(record["extent"]) == _names(recomputed)
        assert record["support"] == len(recomputed)
        source = unpruned_by_id[record["unpruned_concept_id"]]
        assert sorted(source["extent"]) == sorted(record["extent"])
        assert sorted(source["intent"]) == sorted(record["intent"])
