"""Section 7 已封存的 10 對交替量測與重跑產物驗收。"""
import os
import shlex
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
TESTS = Path(__file__).resolve().parent
for path in (EXPERIMENTS, TESTS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
from _locations import APRIORI_PRUNING_RUNS
from apriori_pruning_timing_test_support import (
    TIMING_SCRIPT, benchmark_run_dir, read, resolve, sha,
)
from concept_pruning_result_checks import compare_rerun_groups
from concept_pruning_timing_acceptance import timing_acceptance_checks


def _timing_entries():
    entries = []
    for manifest_path in APRIORI_PRUNING_RUNS.glob("*/manifest.json"):
        manifest = read(manifest_path)
        if manifest.get("script") != TIMING_SCRIPT:
            continue
        result_path = manifest_path.parent / "result.json"
        if result_path.is_file():
            entries.append({
                "run_dir": manifest_path.parent,
                "manifest": manifest,
                "result": read(result_path),
                "context": read(manifest_path.parent / "context.json"),
            })
    return sorted(entries, key=lambda entry: entry["run_dir"].name)


@pytest.fixture(scope="module")
def committed_timing():
    entries = _timing_entries()
    primaries = [
        entry for entry in entries if "source_record" not in entry["manifest"]]
    reruns = [
        entry for entry in entries if "source_record" in entry["manifest"]]
    assert len(primaries) == 1
    assert reruns
    primary = primaries[0]
    matching = [
        entry for entry in reruns
        if entry["manifest"]["source_record"].get("run_id")
        == primary["manifest"]["run_id"]
    ]
    assert matching
    rerun = matching[-1]
    primary["settings"] = read(primary["run_dir"] / "settings.json")
    primary["pruning_records"] = read(
        primary["run_dir"] / "pruning-records.json")
    primary["summary"] = (
        primary["run_dir"] / "meeting-summary.md").read_text(encoding="utf-8")
    rerun["summary"] = (
        rerun["run_dir"] / "meeting-summary.md").read_text(encoding="utf-8")
    return {"primary": primary, "rerun": rerun, "all": entries}


def test_committed_primary_timing_run_is_complete_and_recomputable(
        committed_timing):
    entry = committed_timing["primary"]
    result = entry["result"]
    context = entry["context"]
    run_dir = entry["run_dir"]
    manifest = entry["manifest"]
    assert result["acceptance"]["passed"] is True
    assert timing_acceptance_checks(context, result)["passed"] is True
    assert manifest["acceptance_passed"] is True
    assert manifest["script"] == TIMING_SCRIPT
    assert manifest["context"]["sha256"] == sha(run_dir / "context.json")
    measurement = result["measurement"]
    assert len(measurement["pairs"]) == 10
    assert measurement["summary"]["sample_count"] == 10
    assert len(measurement["warmup"]["order"]) == 2
    first_groups = [pair["first_group"] for pair in measurement["pairs"]]
    assert all(
        first_groups[index] != first_groups[index - 1]
        for index in range(1, len(first_groups)))
    references = result["references"]
    assert resolve(references["context"]["path"]) == run_dir / "context.json"
    assert references["context"]["sha256"] == sha(run_dir / "context.json")
    assert resolve(references["unpruned_result"]["path"]) == (
        benchmark_run_dir() / "result.json")
    assert resolve(references["pruning_records"]["path"]) == (
        run_dir / "pruning-records.json")
    assert references["pruning_records"]["sha256"] == sha(
        run_dir / "pruning-records.json")
    assert entry["settings"]["measurement_settings"]["pair_count"] == 10
    assert entry["settings"]["acceptance_passed"] is True
    tokens = shlex.split(manifest["rerun_command"])
    assert resolve(tokens[tokens.index("--context") + 1]) == (
        run_dir / "context.json")
    groups = result["verification"]["pruning_comparison"]["groups"]
    records = entry["pruning_records"]["records"]
    assert records == groups["pruned"]["enumeration"]["pruning_records"]
    assert records
    threshold = context["distance"]["minimum_size"]
    columns = context["matrix"]["columns"]
    people = context["matrix"]["people"]
    values = context["matrix"]["values"]
    positions = {column: index for index, column in enumerate(columns)}
    for record in records:
        matching = [
            person for person, row in zip(people, values)
            if all(row[positions[attribute]] for attribute in record["intent"])
        ]
        assert record["support"] == len(matching)
        assert record["support"] < threshold
    assert "10 對交替量測" in entry["summary"]
    assert "重跑" not in entry["summary"].splitlines()[0]
    assert result["versions"]["enumerator_version"] in entry["summary"]
    assert "分群演算法版本" in entry["summary"]
    assert "距離矩陣演算法版本" not in entry["summary"]
    assert "pruning-records.json" in entry["summary"]
    for label in ("保留概念", "走訪分支", "剪除分支"):
        assert label in entry["summary"]
    assert entry["summary"].count("| 106 | 106 | 0 |") == 10
    assert entry["summary"].count("| 67 | 101 | 34 |") == 10
    unpruned_link = Path(os.path.relpath(
        resolve(references["unpruned_result"]["path"]), run_dir)).as_posix()
    assert f"]({unpruned_link})" in entry["summary"]
    assert (run_dir / unpruned_link).resolve().is_file()


def test_committed_rerun_matches_primary_results_and_saves_new_times(
        committed_timing):
    primary = committed_timing["primary"]
    rerun = committed_timing["rerun"]
    result = rerun["result"]
    manifest = rerun["manifest"]
    run_dir = rerun["run_dir"]
    assert result["acceptance"]["passed"] is True
    assert timing_acceptance_checks(rerun["context"], result)["passed"] is True
    assert manifest["acceptance_passed"] is True
    assert result["rerun_comparison"]["passed"] is True
    assert manifest["rerun_comparison"]["passed"] is True
    rerun_checks = result["rerun_comparison"]["checks"]
    assert rerun_checks["source_acceptance_passed"] is True
    assert rerun_checks["source_measurement_counts_match_results"] is True
    assert rerun_checks["measurement_counts_match_source_results"] is True
    assert result["context"]["sha256"] == primary["result"]["context"]["sha256"]
    assert manifest["context"]["sha256"] == primary["manifest"]["context"]["sha256"]
    source = result["source_record"]
    assert source["run_id"] == primary["manifest"]["run_id"]
    assert source["result"]["sha256"] == sha(primary["run_dir"] / "result.json")
    assert source["context"]["sha256"] == sha(primary["run_dir"] / "context.json")
    checks = compare_rerun_groups(
        primary["result"]["verification"]["pruning_comparison"]["groups"],
        result["verification"]["pruning_comparison"]["groups"])
    assert checks and all(checks.values())
    for name in ("unpruned", "pruned"):
        primary_counts = primary["result"]["verification"][
            "pruning_comparison"]["groups"][name]["enumeration"]["counts"]
        rerun_counts = result["verification"]["pruning_comparison"]["groups"][
            name]["enumeration"]["counts"]
        assert rerun_counts == primary_counts
    assert len(result["measurement"]["pairs"]) == 10
    assert result["measurement"]["summary"]["sample_count"] == 10
    for pair in result["measurement"]["pairs"]:
        for group in ("unpruned", "pruned"):
            assert set(pair["runs"][group]["durations"]) == {
                "concept_generation", "candidate_filtering",
                "clustering", "total"}
            assert set(pair["runs"][group]["counts"]) == {
                "retained_concepts", "visited_branches", "pruned_branches"}
    references = result["references"]
    assert references["pruning_records"]["sha256"] == sha(
        run_dir / "pruning-records.json")
    assert references["unpruned_result"]["sha256"] == (
        primary["result"]["references"]["unpruned_result"]["sha256"])
    assert references["context"]["sha256"] == sha(run_dir / "context.json")
    tokens = shlex.split(result["rerun_command"])
    assert resolve(tokens[tokens.index("--context") + 1]) == (
        run_dir / "context.json")
    assert "10 對交替量測重跑" in rerun["summary"]
    assert "pruning-records.json" in rerun["summary"]
    assert "保留概念" in rerun["summary"] and "剪除分支" in rerun["summary"]
