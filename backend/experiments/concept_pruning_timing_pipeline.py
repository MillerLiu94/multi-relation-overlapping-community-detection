"""以同一列舉器分階段計時執行未剪枝與剪枝流程。"""
import time

from concept_pruning_pipeline import (
    assemble_pipeline, candidate_stage, clustering_stage, enumerate_stage,
)
from concept_pruning_timing_stats import DURATION_STAGES

COUNT_FIELDS = ("retained_concepts", "visited_branches", "pruned_branches")
TIMED_STAGES = DURATION_STAGES[:-1]
NANOSECONDS_PER_SECOND = 1_000_000_000


def _seconds(start, end):
    return (end - start) / NANOSECONDS_PER_SECOND


def run_timed_pipeline(context, pruning, prepared, *,
                       clock=time.perf_counter_ns):
    start = clock()
    enumeration = enumerate_stage(context, pruning)
    after_enumeration = clock()
    candidate_selection = candidate_stage(context, prepared, enumeration)
    after_candidates = clock()
    clustering_result = clustering_stage(prepared, candidate_selection)
    end = clock()
    durations = {
        "concept_generation": _seconds(start, after_enumeration),
        "candidate_filtering": _seconds(after_enumeration, after_candidates),
        "clustering": _seconds(after_candidates, end),
    }
    durations["total"] = sum(durations.values())
    counts = enumeration.get("counts") or {}
    result = assemble_pipeline(
        context, pruning, enumeration, candidate_selection, clustering_result)
    return {
        "result": result,
        "measurement": {
            "durations": durations,
            "counts": {
                field: counts.get(field) for field in COUNT_FIELDS},
        },
    }
