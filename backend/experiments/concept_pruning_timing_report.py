"""計時量測的結果、設定與執行清單內容。"""
from dataclasses import dataclass

from concept_pruning_run_support import context_summary, distance_settings
from concept_pruning_timing_measure import PAIR_COUNT
from concept_pruning_timing_pipeline import TIMED_STAGES
from concept_pruning_timing_stats import (
    DIFFERENCE_RULE, DURATION_STAGES, QUANTILE_METHOD,
)
from experiment_common import dict_or_empty

TIMING_SCRIPT = "backend/experiments/run_apriori_pruning_timing.py"
TIMING_METHOD = (
    "one-round RCA scaled person context unpruned versus search-time "
    "pruned 10 alternating paired timing comparison"
)


@dataclass(frozen=True)
class TimingMetadata:
    run_id: str
    created_at: str
    context: dict
    context_record: dict
    environment: dict
    command: str
    rerun_command: str


def version_info(context):
    distance = context["distance"]
    settings = context["settings"]
    return {
        "enumerator_version": settings.get("enumerator_version"),
        "candidate_clustering_version": distance.get(
            "candidate_clustering_version"),
        "candidate_clustering_rule": distance.get(
            "candidate_clustering_rule"),
        "clustering_algorithm_version": distance.get("algorithm_version"),
        "candidate_rule": settings.get("candidate_rule"),
    }


def timing_input(context):
    benchmark = dict_or_empty(context.get("benchmark"))
    source = dict_or_empty(context.get("source"))
    return {
        "dataset_id": context.get("dataset_id"),
        "data_version": context.get("data_version"),
        "selected_key": benchmark.get("selected_key"),
        "selection_record": benchmark.get("selection_record"),
        "source_stage": source.get("source_stage"),
        "scaling_rule": source.get("scaling_rule"),
        "rca_rounds": source.get("rca_rounds"),
    }


def measurement_settings():
    return {
        "warmup_runs_per_group": 1,
        "pair_count": PAIR_COUNT,
        "pair_order_rule": "adjacent_pairs_alternate_first_group",
        "timed_stages": list(TIMED_STAGES),
        "reported_stages": list(DURATION_STAGES),
        "difference_rule": DIFFERENCE_RULE,
        "difference_direction": "unpruned_minus_pruned",
        "quantile_method": QUANTILE_METHOD,
        "timing_clock": "time.perf_counter_ns",
        "excluded_from_timing": [
            "data_loading", "verification", "report_writing",
        ],
    }


def _execution_fields(meta):
    return {
        "run_id": meta.run_id,
        "created_at": meta.created_at,
        "script": TIMING_SCRIPT,
        "method": TIMING_METHOD,
        "command": meta.command,
        "rerun_command": meta.rerun_command,
        "environment": meta.environment,
        "source": meta.context["source"],
        "formal_e5_baseline": meta.context["formal_e5_baseline"],
        "settings": meta.context["settings"],
        "distance_settings": distance_settings(meta.context["distance"]),
        "versions": version_info(meta.context),
        "timing_input": timing_input(meta.context),
        "context": meta.context_record,
        "context_summary": context_summary(meta.context),
    }


def result_payload(meta, *, measurement, verification, references,
                   acceptance, source_record=None, rerun_comparison=None):
    result = {
        **_execution_fields(meta),
        "references": references,
        "measurement": measurement,
        "verification": verification,
        "acceptance": acceptance,
    }
    if source_record is not None:
        result["source_record"] = source_record
    if rerun_comparison is not None:
        result["rerun_comparison"] = rerun_comparison
    return result


def settings_payload(meta, result):
    payload = {
        **_execution_fields(meta),
        "context_file": meta.context_record,
        "references": result["references"],
        "measurement_settings": measurement_settings(),
        "measurement_summary": result["measurement"]["summary"],
        "acceptance_passed": result["acceptance"]["passed"],
    }
    if "source_record" in result:
        payload["source_record"] = result["source_record"]
    return payload


def manifest_payload(result):
    measurement = dict_or_empty(result.get("measurement"))
    warmup = dict_or_empty(measurement.get("warmup"))
    payload = {
        "run_id": result["run_id"],
        "created_at": result["created_at"],
        "script": TIMING_SCRIPT,
        "command": result["command"],
        "rerun_command": result["rerun_command"],
        "environment": result["environment"],
        "context": result["context"],
        "versions": result["versions"],
        "references": result["references"],
        "settings": "settings.json",
        "result": "result.json",
        "meeting_summary": "meeting-summary.md",
        "pruning_records": "pruning-records.json",
        "acceptance_passed": result["acceptance"]["passed"],
        "measurement": {
            "warmup_run_count": len(warmup.get("order") or []),
            "pair_count": len(measurement.get("pairs") or []),
            "summary": measurement.get("summary"),
        },
    }
    if "source_record" in result:
        payload["source_record"] = result["source_record"]
    if "rerun_comparison" in result:
        payload["rerun_comparison"] = {
            "source_run_id": result["rerun_comparison"].get("source_run_id"),
            "passed": result["rerun_comparison"].get("passed") is True,
        }
    return payload
