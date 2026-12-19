"""Section 7 計時量測驗收對缺漏、順序、摘要與自報資料的拒絕測試。"""
import copy
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
TESTS = Path(__file__).resolve().parent
for path in (EXPERIMENTS, TESTS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
from _locations import APRIORI_PRUNING_RUNS
from apriori_pruning_timing_test_support import TIMING_SCRIPT, read
from concept_pruning_timing_acceptance import timing_acceptance_checks
from concept_pruning_timing_inputs import rerun_comparison


@pytest.fixture(scope="module")
def saved_timing():
    for manifest_path in APRIORI_PRUNING_RUNS.glob("*/manifest.json"):
        manifest = read(manifest_path)
        if (manifest.get("script") == TIMING_SCRIPT
                and "source_record" not in manifest):
            run_dir = manifest_path.parent
            return {
                "run_dir": run_dir,
                "context": read(run_dir / "context.json"),
                "result": read(run_dir / "result.json"),
            }
    raise AssertionError("找不到已封存的計時量測執行。")


def _accept(saved_timing, result):
    return timing_acceptance_checks(saved_timing["context"], result)


def test_acceptance_rejects_missing_pair_and_non_alternating_first_groups(
        saved_timing):
    result = copy.deepcopy(saved_timing["result"])
    result["measurement"]["pairs"] = result["measurement"]["pairs"][:9]
    acceptance = _accept(saved_timing, result)
    assert acceptance["checks"]["measurement_pair_count_is_ten"] is False
    assert acceptance["passed"] is False

    result = copy.deepcopy(saved_timing["result"])
    first = result["measurement"]["pairs"][0]
    second = result["measurement"]["pairs"][1]
    second["first_group"] = first["first_group"]
    second["order"] = list(first["order"])
    acceptance = _accept(saved_timing, result)
    assert acceptance["checks"][
        "measurement_adjacent_pairs_alternate_first_group"] is False
    assert acceptance["passed"] is False


def test_acceptance_rejects_tampered_summary_differences_and_totals(
        saved_timing):
    result = copy.deepcopy(saved_timing["result"])
    result["measurement"]["summary"]["stages"]["clustering"]["median"] += 1
    acceptance = _accept(saved_timing, result)
    assert acceptance["checks"]["summary_recomputable_from_pairs"] is False
    assert acceptance["passed"] is False

    result = copy.deepcopy(saved_timing["result"])
    result["measurement"]["paired_differences"][0]["differences"]["total"] += 1
    acceptance = _accept(saved_timing, result)
    assert acceptance["checks"]["pairwise_differences_match_runs"] is False
    assert acceptance["passed"] is False

    result = copy.deepcopy(saved_timing["result"])
    result["measurement"]["pairs"][0]["runs"]["unpruned"]["durations"][
        "total"] += 1
    acceptance = _accept(saved_timing, result)
    assert acceptance["checks"]["measurement_pair_runs_valid"] is False
    assert acceptance["passed"] is False


def test_acceptance_rejects_tampered_counts_and_self_reported_results(
        saved_timing):
    result = copy.deepcopy(saved_timing["result"])
    result["measurement"]["pairs"][0]["runs"]["pruned"]["counts"][
        "visited_branches"] += 1
    acceptance = _accept(saved_timing, result)
    assert acceptance["checks"]["measurement_pair_runs_valid"] is False
    assert acceptance["checks"][
        "measurement_counts_match_verified_groups"] is False
    assert acceptance["passed"] is False

    result = copy.deepcopy(saved_timing["result"])
    groups = result["verification"]["pruning_comparison"]["groups"]
    groups["pruned"]["clustering_result"]["communities"] = (
        groups["pruned"]["clustering_result"]["communities"][:-1])
    acceptance = _accept(saved_timing, result)
    assert acceptance["checks"]["verification_pruning_comparison_passed"] is False
    assert acceptance["passed"] is False


def test_acceptance_rejects_missing_links_and_rerun_mismatch(saved_timing):
    result = copy.deepcopy(saved_timing["result"])
    result["references"]["unpruned_result"]["path"] = "missing-result.json"
    acceptance = _accept(saved_timing, result)
    assert acceptance["checks"]["reference_unpruned_result_matches_file"] is False
    assert acceptance["passed"] is False

    result = copy.deepcopy(saved_timing["result"])
    result["references"]["pruning_records"]["sha256"] = "0" * 64
    acceptance = _accept(saved_timing, result)
    assert acceptance["checks"][
        "reference_pruning_records_matches_file"] is False
    assert acceptance["passed"] is False

    rerun = None
    for manifest_path in APRIORI_PRUNING_RUNS.glob("*/manifest.json"):
        manifest = read(manifest_path)
        if (manifest.get("script") == TIMING_SCRIPT
                and "source_record" in manifest):
            rerun = {
                "context": read(manifest_path.parent / "context.json"),
                "result": read(manifest_path.parent / "result.json"),
            }
            break
    assert rerun is not None
    tampered = copy.deepcopy(rerun["result"])
    groups = tampered["verification"]["pruning_comparison"]["groups"]
    groups["pruned"]["enumeration"]["counts"]["pruned_branches"] = 0
    acceptance = timing_acceptance_checks(rerun["context"], tampered)
    assert acceptance["checks"]["rerun_comparison_passed"] is False
    assert acceptance["passed"] is False


def test_rerun_comparison_requires_source_acceptance_and_measurement_counts(
        saved_timing):
    rerun = None
    for manifest_path in APRIORI_PRUNING_RUNS.glob("*/manifest.json"):
        manifest = read(manifest_path)
        if (manifest.get("script") == TIMING_SCRIPT
                and "source_record" in manifest):
            rerun = read(manifest_path.parent / "result.json")
            break
    assert rerun is not None
    source = copy.deepcopy(saved_timing["result"])
    source_groups = source["verification"]["pruning_comparison"]["groups"]
    groups = rerun["verification"]["pruning_comparison"]["groups"]
    args = (
        groups, rerun["context"], rerun["references"],
        rerun["measurement"],
    )
    assert rerun_comparison(source, *args)["passed"] is True

    rejected = copy.deepcopy(source)
    rejected["acceptance"]["passed"] = False
    checks = rerun_comparison(rejected, *args)["checks"]
    assert checks["source_acceptance_passed"] is False

    rejected = copy.deepcopy(source)
    rejected["measurement"]["pairs"][0]["runs"]["pruned"]["counts"][
        "visited_branches"] += 1
    checks = rerun_comparison(rejected, *args)["checks"]
    assert checks["source_measurement_counts_match_results"] is False

    bad_measurement = copy.deepcopy(rerun["measurement"])
    bad_measurement["pairs"][0]["runs"]["unpruned"]["counts"][
        "visited_branches"] += 1
    checks = rerun_comparison(
        source, groups, rerun["context"], rerun["references"],
        bad_measurement)["checks"]
    assert checks["measurement_counts_match_source_results"] is False
    assert source_groups["unpruned"]["enumeration"]["counts"][
        "visited_branches"] == 106
