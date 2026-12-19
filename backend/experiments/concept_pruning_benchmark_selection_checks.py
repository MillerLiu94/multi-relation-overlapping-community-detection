"""較大合成計時脈絡的選定紀錄、雜湊與排序重算驗收。"""
from pathlib import Path

from _locations import ROOT
from concept_pruning_benchmark_cases import SELECTION_VERSION
from concept_pruning_benchmark_selection_metrics import (
    context_criteria_match, metrics_eligible, metrics_match,
    recomputed_metrics, valid_criteria,
)
from concept_pruning_context import file_sha256, read_json
from experiment_common import dict_or_empty


def _selection_path(benchmark):
    record = dict_or_empty(benchmark.get("selection_record"))
    path_text = record.get("path")
    expected = record.get("sha256")
    if not isinstance(path_text, str) or not path_text:
        return None, None
    if not isinstance(expected, str) or not expected:
        return None, None
    path = Path(path_text)
    if not path.is_absolute():
        path = ROOT / path
    return path, expected


def _load_selection_document(benchmark):
    path, expected = _selection_path(benchmark)
    if path is None or not path.is_file():
        return None
    if file_sha256(path) != expected:
        return None
    try:
        document = read_json(path)
    except (OSError, ValueError):
        return None
    return document if isinstance(document, dict) else None


def _selected_metadata_matches(benchmark, document):
    return (
        benchmark.get("selection_version") == SELECTION_VERSION
        and document.get("selection_version") == SELECTION_VERSION
        and benchmark.get("selected_data_version")
        == document.get("selected_data_version")
        and bool(benchmark.get("selected_key"))
        and benchmark.get("selected_key") == document.get("selected_key")
        and benchmark.get("criteria") == document.get("criteria")
    )


def _ranking_recomputed(benchmark, document):
    criteria = dict_or_empty(benchmark.get("criteria"))
    entries = document.get("candidates")
    if not valid_criteria(criteria) or not isinstance(entries, list) or not entries:
        return False
    eligible = []
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(
                entry.get("metrics"), dict):
            return False
        expected = metrics_eligible(criteria, entry["metrics"])
        if entry.get("eligible") is not expected:
            return False
        if expected:
            eligible.append(entry)
    if not eligible:
        return False
    ranking = criteria["ranking"]
    if any(type(entry["metrics"].get(field)) is not int
           for entry in eligible for field in ranking):
        return False
    ranked = sorted(
        eligible,
        key=lambda entry: tuple(entry["metrics"][field] for field in ranking),
        reverse=True)
    if any(entry.get("rank") != index for index, entry in enumerate(ranked, 1)):
        return False
    selected = document.get("selected")
    if not isinstance(selected, dict) or selected.get("rank") != 1:
        return False
    if selected.get("eligible") is not True:
        return False
    return (
        selected.get("key") == ranked[0].get("key")
        and selected.get("key") == benchmark.get("selected_key")
    )


def benchmark_selection_checks(context, pipeline_result=None,
                               pruning_comparison=None):
    context = dict_or_empty(context)
    benchmark = context.get("benchmark")
    if benchmark is None:
        return {}
    benchmark = dict_or_empty(benchmark)
    document = _load_selection_document(benchmark)
    metadata_valid = (
        isinstance(document, dict)
        and isinstance(benchmark.get("selection_record"), dict)
        and _selected_metadata_matches(benchmark, document)
    )
    recorded = bool(metadata_valid and document is not None)
    recomputed = recomputed_metrics(context, pipeline_result, pruning_comparison)
    effective = {**dict_or_empty(benchmark.get("metrics")), **recomputed}
    criteria = dict_or_empty(benchmark.get("criteria"))
    conditions = bool(
        recorded
        and valid_criteria(criteria)
        and context_criteria_match(context, criteria)
        and metrics_eligible(criteria, effective)
    )
    return {
        "benchmark_selection_recorded": recorded,
        "benchmark_selection_conditions_hold": conditions,
        "benchmark_selection_metrics_match_results": bool(
            document is not None and metrics_match(
                benchmark, document, recomputed)),
        "benchmark_selection_ranking_recomputed": bool(
            document is not None and _ranking_recomputed(benchmark, document)),
    }
