"""暖機與 10 對交替順序量測流程。"""
import time

from concept_pruning_groups import GROUP_NAMES
from concept_pruning_timing_pipeline import run_timed_pipeline

GROUPS = GROUP_NAMES
PAIR_COUNT = 10


def _measure(context, prepared, group, clock):
    return run_timed_pipeline(
        context, group == "pruned", prepared, clock=clock)["measurement"]


def run_warmup(context, prepared, *, clock=time.perf_counter_ns):
    order = list(GROUPS)
    runs = {
        group: _measure(context, prepared, group, clock)
        for group in order
    }
    return {"order": order, "runs": runs}


def run_pairs(context, prepared, *, pair_count=PAIR_COUNT,
              clock=time.perf_counter_ns):
    pairs = []
    for index in range(1, pair_count + 1):
        first = GROUPS[(index - 1) % 2]
        second = GROUPS[0] if first == GROUPS[1] else GROUPS[1]
        order = [first, second]
        runs = {}
        for group in order:
            runs[group] = _measure(context, prepared, group, clock)
        pairs.append({
            "pair": index,
            "first_group": first,
            "order": order,
            "runs": runs,
        })
    return pairs
