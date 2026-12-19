"""Section 7 較大合成計時脈絡以保存命令重跑的驗收。"""
import json
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import run_apriori_pruning_benchmark as script
from experiment_common import short_tuple

REPO = Path(__file__).resolve().parents[2]


def _resolve(token):
    path = Path(token)
    return path.resolve() if path.is_absolute() else (REPO / path).resolve()


def _signature(result):
    candidates = result["candidate_selection"]["candidates"]
    by_id = {row["concept_id"]: row for row in candidates}
    communities = result["clustering_result"]["communities"]
    return {
        "concepts": {
            (tuple(sorted(short_tuple(row["extent"]))), frozenset(row["intent"]))
            for row in result["enumeration"]["concepts"]
        },
        "candidates": {
            (tuple(sorted(short_tuple(row["people"]))), frozenset(row["intent"]),
             tuple(sorted(row["relation_attributes"])),
             tuple(sorted(row["initial_concepts"])),
             frozenset(tuple(pair) for pair in row["supporting_pairs"]))
            for row in candidates
        },
        "communities": {
            (tuple(sorted(short_tuple(group["people"]))),
             frozenset((
                 tuple(sorted(short_tuple(by_id[source["candidate_id"]]["people"]))),
                 tuple(sorted(source["initial_concepts"])),
                 tuple(sorted(source["relation_attributes"])),
                 frozenset(tuple(pair) for pair in source["supporting_pairs"]),
             ) for source in group["candidate_sources"]))
            for group in communities
        },
        "overlap": tuple(sorted(short_tuple(
            result["clustering_result"]["overlapping_members"]))),
    }


@pytest.fixture(scope="module")
def frozen_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("apriori-benchmark-replay")
    info = script.run(output_root=root, run_id="benchmark-run")
    run_dir = Path(info["run_dir"])
    return {
        "root": root, "run_dir": run_dir,
        "result": json.loads((run_dir / "result.json").read_text(encoding="utf-8")),
        "manifest": json.loads((run_dir / "manifest.json").read_text(encoding="utf-8")),
    }


def test_saved_command_reruns_benchmark_from_archived_context(frozen_run):
    manifest = frozen_run["manifest"]
    tokens = shlex.split(manifest["rerun_command"])
    assert _resolve(tokens[0]) == Path(sys.executable).resolve()
    assert tokens[1] == "backend/experiments/run_apriori_pruning.py"
    context_path = _resolve(tokens[tokens.index("--context") + 1])
    assert context_path == frozen_run["run_dir"] / "context.json"
    completed = subprocess.run(
        tokens, cwd=REPO, check=True, capture_output=True, text=True)
    new_manifest_path = Path(completed.stdout.strip())
    new_dir = new_manifest_path.parent
    assert new_dir.parent == frozen_run["root"] and new_dir != frozen_run["run_dir"]
    new_result = json.loads((new_dir / "result.json").read_text(encoding="utf-8"))
    new_manifest = json.loads(new_manifest_path.read_text(encoding="utf-8"))
    assert new_result["acceptance"]["passed"] is True
    assert new_result["rerun_comparison"]["passed"] is True
    assert new_result["pruning_comparison"]["passed"] is True
    assert new_result["benchmark_selection"]["selected_key"] == (
        frozen_run["result"]["benchmark_selection"]["selected_key"])
    assert _signature(new_result) == _signature(frozen_run["result"])
    for name in ("unpruned", "pruned"):
        source = frozen_run["result"]["pruning_comparison"]["groups"][name]
        target = new_result["pruning_comparison"]["groups"][name]
        assert source["enumeration"]["counts"] == target["enumeration"]["counts"]
        assert source["enumeration"]["pruning_records"] == (
            target["enumeration"]["pruning_records"])
    assert new_result["source_record"]["run_id"] == "benchmark-run"
    assert new_manifest["acceptance_passed"] is True
    assert new_manifest["benchmark_selection"]["selected_data_version"] == (
        frozen_run["result"]["source"]["data_version"])
    assert new_result["context"]["sha256"] == new_manifest["context"]["sha256"]
    assert "較大合成計時脈絡未剪枝基準" in (
        new_dir / "meeting-summary.md").read_text(encoding="utf-8")
