"""較大合成計時脈絡的基準、低支持度概念與可剪分支驗收。"""
from pathlib import Path

from _locations import ROOT
from concept_pruning_benchmark_cases import SELECTION_VERSION
from concept_pruning_context import file_sha256
from experiment_common import dict_or_empty

SIX_PERSON_DATASET_ID = "candidateScopeSix"


def is_six_person_context(context):
    return (
        isinstance(context, dict)
        and context.get("dataset_id") == SIX_PERSON_DATASET_ID
    )


def _concepts(result):
    enumeration = dict_or_empty(dict_or_empty(result).get("enumeration"))
    concepts = enumeration.get("concepts")
    return concepts if isinstance(concepts, list) else []


def _candidates(result):
    selection = dict_or_empty(
        dict_or_empty(result).get("candidate_selection"))
    candidates = selection.get("candidates")
    return candidates if isinstance(candidates, list) else []


def benchmark_baseline_checks(context, pipeline_result):
    context = dict_or_empty(context)
    people = dict_or_empty(context.get("matrix")).get("people")
    people = people if isinstance(people, list) else []
    threshold = dict_or_empty(context.get("distance")).get("minimum_size")
    valid_threshold = type(threshold) is int and threshold > 0
    concepts = _concepts(pipeline_result)
    candidates = _candidates(pipeline_result)
    low_support = [
        row for row in concepts
        if isinstance(row, dict) and isinstance(row.get("extent"), list)
        and valid_threshold and len(row["extent"]) < threshold
    ] if valid_threshold else []
    return {
        "benchmark_context_larger_than_six_people": len(people) > 6,
        "benchmark_candidates_nonempty": bool(candidates) and all(
            isinstance(row, dict) for row in candidates),
        "benchmark_low_support_closed_concept_present": bool(low_support),
        "benchmark_unpruned_concepts_have_extent_and_intent": bool(concepts)
        and all(
            isinstance(row, dict)
            and isinstance(row.get("extent"), list)
            and isinstance(row.get("intent"), list)
            for row in concepts),
    }


def benchmark_pruning_checks(pruning_comparison):
    groups = dict_or_empty(dict_or_empty(pruning_comparison).get("groups"))
    pruned = dict_or_empty(groups.get("pruned"))
    enumeration = dict_or_empty(pruned.get("enumeration"))
    counts = dict_or_empty(enumeration.get("counts"))
    records = enumeration.get("pruning_records")
    return {
        "benchmark_prunable_branches_present": (
            type(counts.get("pruned_branches")) is int
            and counts["pruned_branches"] > 0
            and isinstance(records, list)
            and len(records) == counts["pruned_branches"]),
    }


def _selection_file_matches(benchmark):
    record = dict_or_empty(benchmark.get("selection_record"))
    path_text = record.get("path")
    expected = record.get("sha256")
    if not isinstance(path_text, str) or not path_text:
        return False
    if not isinstance(expected, str) or not expected:
        return False
    path = Path(path_text)
    if not path.is_absolute():
        path = ROOT / path
    if not path.is_file():
        return True
    return file_sha256(path) == expected


def _selection_conditions_hold(context, benchmark):
    criteria = dict_or_empty(benchmark.get("criteria"))
    metrics = dict_or_empty(benchmark.get("metrics"))
    distance = dict_or_empty(context.get("distance"))
    source = dict_or_empty(context.get("source"))
    minimum_pruned = criteria.get("minimum_pruned_branches")
    minimum_candidates = criteria.get("minimum_candidates")
    minimum_people = criteria.get("minimum_people_exclusive")
    return (
        type(minimum_people) is int and minimum_people > 0
        and criteria.get("requires_larger_than_six_people") is True
        and type(metrics.get("people")) is int
        and metrics["people"] > minimum_people
        and criteria.get("requires_prunable_branches") is True
        and type(minimum_pruned) is int and minimum_pruned > 0
        and type(metrics.get("pruned_branches")) is int
        and metrics["pruned_branches"] >= minimum_pruned
        and criteria.get("requires_nonempty_candidates") is True
        and type(minimum_candidates) is int and minimum_candidates > 0
        and type(metrics.get("candidate_count")) is int
        and metrics["candidate_count"] >= minimum_candidates
        and criteria.get("minimum_size") == distance.get("minimum_size")
        and criteria.get("distance_threshold") == distance.get("threshold")
        and criteria.get("selected_types") == distance.get("selected_types")
        and criteria.get("scaling_rule") == source.get("scaling_rule")
        and criteria.get("rca_rounds") == source.get("rca_rounds")
    )


def benchmark_selection_checks(context):
    context = dict_or_empty(context)
    benchmark = context.get("benchmark")
    if benchmark is None:
        return {}
    benchmark = dict_or_empty(benchmark)
    selection = dict_or_empty(benchmark.get("selection_record"))
    metadata_valid = (
        benchmark.get("selection_version") == SELECTION_VERSION
        and benchmark.get("selected_data_version")
        == context.get("data_version")
        and bool(benchmark.get("selected_key"))
        and isinstance(selection.get("path"), str)
        and bool(selection.get("path"))
        and isinstance(selection.get("sha256"), str)
        and bool(selection.get("sha256"))
        and isinstance(benchmark.get("criteria"), dict)
    )
    return {
        "benchmark_selection_recorded": (
            metadata_valid and _selection_file_matches(benchmark)),
        "benchmark_selection_conditions_hold": (
            _selection_conditions_hold(context, benchmark)),
    }
