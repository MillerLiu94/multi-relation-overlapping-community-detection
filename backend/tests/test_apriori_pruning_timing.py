"""Section 7 較大合成脈絡的 10 對交替量測、核對與報告驗收。"""
import math
import shlex
import statistics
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
    benchmark_run_dir, read, resolve, sha,
)

STAGES = ("concept_generation", "candidate_filtering", "clustering", "total")
COUNT_FIELDS = ("retained_concepts", "visited_branches", "pruned_branches")


@pytest.fixture(scope="module")
def timing_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("apriori-timing")
    source_dir = benchmark_run_dir()
    info = script.run(
        source_dir / "context.json", output_root=root, run_id="timing-run")
    run_dir = Path(info["run_dir"])
    return {
        "source_dir": source_dir, "root": root, "run_dir": run_dir,
        "info": info,
        "context": read(run_dir / "context.json"),
        "result": read(run_dir / "result.json"),
        "settings": read(run_dir / "settings.json"),
        "manifest": read(run_dir / "manifest.json"),
        "pruning_records": read(run_dir / "pruning-records.json"),
        "summary": (run_dir / "meeting-summary.md").read_text(encoding="utf-8"),
    }


def _quantile(values, fraction):
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = math.floor(position)
    upper = math.ceil(position)
    return ordered[lower] + (
        ordered[upper] - ordered[lower]) * (position - lower)


def test_warmups_and_ten_alternating_pairs_record_stage_times_and_counts(
        timing_run):
    measurement = timing_run["result"]["measurement"]
    warmup = measurement["warmup"]
    assert sorted(warmup["order"]) == ["pruned", "unpruned"]
    assert len(warmup["order"]) == 2
    assert set(warmup["runs"]) == {"unpruned", "pruned"}
    for group in ("unpruned", "pruned"):
        run = warmup["runs"][group]
        assert set(run["durations"]) == set(STAGES)
        assert all(run["durations"][stage] >= 0 for stage in STAGES)
        assert set(run["counts"]) == set(COUNT_FIELDS)
    pairs = measurement["pairs"]
    assert len(pairs) == 10
    first_groups = []
    for index, pair in enumerate(pairs, start=1):
        assert pair["pair"] == index
        assert len(pair["order"]) == 2
        assert set(pair["order"]) == {"unpruned", "pruned"}
        assert pair["first_group"] == pair["order"][0]
        first_groups.append(pair["first_group"])
        for group in ("unpruned", "pruned"):
            run = pair["runs"][group]
            durations = run["durations"]
            assert set(durations) == set(STAGES)
            assert all(
                isinstance(durations[stage], (int, float))
                and not isinstance(durations[stage], bool)
                and durations[stage] >= 0
                for stage in STAGES)
            assert math.isclose(
                durations["total"],
                sum(durations[stage] for stage in STAGES[:-1]),
                rel_tol=1e-9, abs_tol=1e-12)
            assert set(run["counts"]) == set(COUNT_FIELDS)
            assert all(type(value) is int and value >= 0
                       for value in run["counts"].values())
            assert run["counts"]["retained_concepts"] + (
                run["counts"]["pruned_branches"]) == run["counts"]["visited_branches"]
    assert all(
        first_groups[index] != first_groups[index - 1]
        for index in range(1, len(first_groups)))


def test_pairwise_difference_summary_recomputes_from_recorded_runs(timing_run):
    measurement = timing_run["result"]["measurement"]
    pairs = measurement["pairs"]
    summary = measurement["summary"]
    assert summary["sample_count"] == 10
    assert summary["difference_rule"] == "unpruned_minus_pruned"
    assert summary["unit"] == "seconds"
    for stage in STAGES:
        differences = [
            pair["runs"]["unpruned"]["durations"][stage]
            - pair["runs"]["pruned"]["durations"][stage]
            for pair in pairs
        ]
        assert [row["differences"][stage]
                for row in measurement["paired_differences"]] == differences
        q1 = _quantile(differences, 0.25)
        q3 = _quantile(differences, 0.75)
        expected = {
            "median": statistics.median(differences),
            "q1": q1, "q3": q3, "iqr": q3 - q1,
        }
        for field, value in expected.items():
            assert math.isclose(
                summary["stages"][stage][field], value,
                rel_tol=1e-9, abs_tol=1e-12)


def test_verification_checks_groups_sources_baseline_and_pruning_records(
        timing_run):
    result = timing_run["result"]
    context = timing_run["context"]
    assert result["acceptance"]["passed"] is True
    verification = result["verification"]
    assert verification["baseline_comparison"]["passed"] is True
    comparison = verification["pruning_comparison"]
    assert comparison["passed"] is True
    checks = comparison["checks"]
    for name in (
        "threshold_concepts_match", "candidates_match",
        "relation_attributes_match", "supporting_pairs_match",
        "community_sources_match", "communities_match",
        "overlapping_members_match",
        "pruning_record_supports_match_archived_matrix",
        "pruning_record_supports_below_threshold",
        "pruning_records_trace_unpruned_concepts",
    ):
        assert checks[name] is True
    groups = comparison["groups"]
    for pair in result["measurement"]["pairs"]:
        for group in ("unpruned", "pruned"):
            expected = groups[group]["enumeration"]["counts"]
            assert pair["runs"][group]["counts"] == {
                field: expected[field] for field in COUNT_FIELDS}
    threshold = context["distance"]["minimum_size"]
    records = timing_run["pruning_records"]["records"]
    assert records and len(records) == groups["pruned"]["enumeration"]["counts"][
        "pruned_branches"]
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
        assert record["threshold"] == threshold


def test_report_links_records_versions_environment_and_command(timing_run):
    result = timing_run["result"]
    references = result["references"]
    for key in ("context", "unpruned_result", "pruning_records"):
        path = resolve(references[key]["path"])
        assert path.is_file()
        assert sha(path) == references[key]["sha256"]
    assert references["context"]["sha256"] == sha(
        timing_run["run_dir"] / "context.json")
    assert references["pruning_records"]["path"].endswith(
        "pruning-records.json")
    assert references["unpruned_result"]["sha256"] == sha(
        timing_run["source_dir"] / "result.json")
    versions = result["versions"]
    assert versions["enumerator_version"]
    assert versions["candidate_clustering_version"]
    assert result["environment"]["python_version"]
    assert "--context" in result["command"]
    assert "run_apriori_pruning_timing.py" in result["rerun_command"]
    rerun_tokens = shlex.split(result["rerun_command"])
    assert resolve(rerun_tokens[rerun_tokens.index("--context") + 1]) == (
        timing_run["run_dir"] / "context.json").resolve()
    settings = timing_run["settings"]
    assert settings["measurement_settings"]["pair_count"] == 10
    assert settings["measurement_settings"]["warmup_runs_per_group"] == 1
    assert settings["measurement_settings"]["timed_stages"] == list(STAGES[:-1])
    assert settings["measurement_settings"]["reported_stages"] == list(STAGES)
    manifest = timing_run["manifest"]
    assert manifest["acceptance_passed"] is True
    assert manifest["references"] == references
    assert manifest["pruning_records"] == "pruning-records.json"
    assert "10 對交替量測" in timing_run["summary"]
    assert "pruning-records.json" in timing_run["summary"]
    assert versions["enumerator_version"] in timing_run["summary"]
