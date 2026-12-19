"""Section 7 較大合成脈絡 10 對交替量測以保存命令重跑的驗收。"""
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
TESTS = Path(__file__).resolve().parent
for path in (EXPERIMENTS, TESTS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
import run_apriori_pruning_timing as script
from apriori_pruning_timing_test_support import (
    REPO, TIMING_SCRIPT, benchmark_run_dir, read, resolve, sha,
)


def _signature(result):
    groups = result["verification"]["pruning_comparison"]["groups"]
    signature = {}
    for name in ("unpruned", "pruned"):
        group = groups[name]
        candidates = group["candidate_selection"]["candidates"]
        signature[name] = {
            "concepts": {
                (tuple(sorted(row["extent"])), tuple(sorted(row["intent"])))
                for row in group["enumeration"]["concepts"]},
            "candidates": {
                (tuple(sorted(row["people"])), tuple(sorted(row["intent"])),
                 tuple(sorted(row["relation_attributes"])),
                 tuple(sorted(row["initial_concepts"])),
                 frozenset(tuple(pair) for pair in row["supporting_pairs"]))
                for row in candidates},
            "communities": {
                (tuple(sorted(community["people"])), frozenset(
                    (tuple(sorted(source["initial_concepts"])),
                     tuple(sorted(source["relation_attributes"])),
                     frozenset(tuple(pair) for pair in source["supporting_pairs"]))
                    for source in community["candidate_sources"]))
                for community in group["clustering_result"]["communities"]},
            "overlap": tuple(sorted(
                group["clustering_result"]["overlapping_members"])),
            "counts": group["enumeration"]["counts"],
            "pruning_records": group["enumeration"]["pruning_records"],
        }
    return signature


@pytest.fixture(scope="module")
def timing_and_rerun(tmp_path_factory):
    root = tmp_path_factory.mktemp("apriori-timing-replay")
    source_dir = benchmark_run_dir()
    first = script.run(
        source_dir / "context.json", output_root=root, run_id="timing-run")
    first_dir = Path(first["run_dir"])
    manifest = read(first_dir / "manifest.json")
    tokens = shlex.split(manifest["rerun_command"])
    assert resolve(tokens[0]) == Path(sys.executable).resolve()
    assert tokens[1] == TIMING_SCRIPT
    context_path = resolve(tokens[tokens.index("--context") + 1])
    assert context_path == first_dir / "context.json"
    completed = subprocess.run(
        tokens, cwd=REPO, check=True, capture_output=True, text=True)
    new_manifest_path = Path(completed.stdout.strip())
    new_dir = new_manifest_path.parent
    return {
        "root": root, "first_dir": first_dir, "new_dir": new_dir,
        "first_result": read(first_dir / "result.json"),
        "first_manifest": manifest,
        "new_result": read(new_dir / "result.json"),
        "new_manifest": read(new_manifest_path),
        "new_summary": (new_dir / "meeting-summary.md").read_text(
            encoding="utf-8"),
    }


def test_saved_command_reruns_complete_timing_from_archived_context(
        timing_and_rerun):
    first_dir = timing_and_rerun["first_dir"]
    new_dir = timing_and_rerun["new_dir"]
    assert new_dir.parent == timing_and_rerun["root"]
    assert new_dir != first_dir
    new_result = timing_and_rerun["new_result"]
    first_result = timing_and_rerun["first_result"]
    assert new_result["acceptance"]["passed"] is True
    assert new_result["rerun_comparison"]["passed"] is True
    assert new_result["verification"]["pruning_comparison"]["passed"] is True
    assert _signature(new_result) == _signature(first_result)
    for name in ("unpruned", "pruned"):
        assert new_result["verification"]["pruning_comparison"]["groups"][
            name]["enumeration"]["counts"] == (
                first_result["verification"]["pruning_comparison"]["groups"][
                    name]["enumeration"]["counts"])
    source_record = new_result["source_record"]
    assert source_record["run_id"] == "timing-run"
    assert source_record["result"]["sha256"] == sha(
        first_dir / "result.json")
    assert source_record["context"]["sha256"] == sha(
        first_dir / "context.json")
    assert new_result["context"]["sha256"] == first_result["context"]["sha256"]
    references = new_result["references"]
    assert references["unpruned_result"]["sha256"] == (
        first_result["references"]["unpruned_result"]["sha256"])
    assert references["pruning_records"]["sha256"] == sha(
        new_dir / "pruning-records.json")
    assert references["context"]["sha256"] == sha(new_dir / "context.json")


def test_rerun_saves_new_complete_time_record_and_manifest(timing_and_rerun):
    new_result = timing_and_rerun["new_result"]
    measurement = new_result["measurement"]
    assert len(measurement["pairs"]) == 10
    assert len(measurement["warmup"]["order"]) == 2
    assert measurement["summary"]["sample_count"] == 10
    for pair in measurement["pairs"]:
        assert set(pair["order"]) == {"unpruned", "pruned"}
        for group in ("unpruned", "pruned"):
            run = pair["runs"][group]
            assert set(run["durations"]) == {
                "concept_generation", "candidate_filtering",
                "clustering", "total"}
            assert set(run["counts"]) == {
                "retained_concepts", "visited_branches", "pruned_branches"}
    manifest = timing_and_rerun["new_manifest"]
    assert manifest["acceptance_passed"] is True
    assert manifest["rerun_comparison"]["passed"] is True
    assert manifest["source_record"]["run_id"] == "timing-run"
    assert manifest["context"]["sha256"] == new_result["context"]["sha256"]
    assert "10 對交替量測重跑" in timing_and_rerun["new_summary"]
    assert "--context" in manifest["rerun_command"]
    assert new_result["script"] == TIMING_SCRIPT
