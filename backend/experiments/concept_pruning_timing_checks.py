"""計時量測結構、順序、摘要重算與分支計數的驗收檢查。"""
import math

from concept_pruning_groups import GROUP_NAMES
from concept_pruning_timing_measure import PAIR_COUNT
from concept_pruning_timing_pipeline import COUNT_FIELDS
from concept_pruning_timing_stats import DURATION_STAGES, paired_differences, summarize_pairs
from experiment_common import dict_or_empty

GROUPS = GROUP_NAMES


def _is_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _values_match(left, right):
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return _is_number(left) and _is_number(right) and math.isclose(
            left, right, rel_tol=1e-9, abs_tol=1e-12)
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(
            _values_match(left[key], right[key]) for key in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _values_match(a, b) for a, b in zip(left, right))
    return left == right


def _valid_durations(run):
    durations = dict_or_empty(run).get("durations")
    if not isinstance(durations, dict) or set(durations) != set(DURATION_STAGES):
        return False
    if not all(_is_number(durations[stage]) and durations[stage] >= 0
               for stage in DURATION_STAGES):
        return False
    expected_total = sum(
        durations[stage] for stage in DURATION_STAGES[:-1])
    return math.isclose(
        durations["total"], expected_total, rel_tol=1e-9, abs_tol=1e-12)


def _valid_counts(counts):
    if not isinstance(counts, dict) or set(counts) != set(COUNT_FIELDS):
        return False
    if not all(type(counts[field]) is int and counts[field] >= 0
               for field in COUNT_FIELDS):
        return False
    return counts["retained_concepts"] + (
        counts["pruned_branches"]) == counts["visited_branches"]


def _valid_run(run):
    return (
        isinstance(run, dict)
        and _valid_durations(run)
        and _valid_counts(run.get("counts"))
    )


def _warmup_checks(warmup):
    if not isinstance(warmup, dict):
        return False
    order = warmup.get("order")
    runs = warmup.get("runs")
    order_valid = (
        isinstance(order, list)
        and len(order) == 2
        and set(order) == set(GROUPS)
    )
    runs_valid = (
        isinstance(runs, dict)
        and set(runs) == set(GROUPS)
        and all(_valid_run(runs.get(group)) for group in GROUPS)
    )
    return order_valid and runs_valid


def _pair_checks(pairs):
    if not isinstance(pairs, list):
        return {
            "measurement_pair_count_is_ten": False,
            "measurement_pairs_numbered_in_order": False,
            "measurement_pair_orders_valid": False,
            "measurement_adjacent_pairs_alternate_first_group": False,
            "measurement_pair_runs_valid": False,
        }
    count_ok = len(pairs) == PAIR_COUNT
    numbered = all(
        isinstance(pair, dict) and pair.get("pair") == index
        for index, pair in enumerate(pairs, start=1))
    orders_valid = True
    runs_valid = True
    first_groups = []
    for pair in pairs:
        if not isinstance(pair, dict):
            orders_valid = False
            runs_valid = False
            first_groups.append(None)
            continue
        order = pair.get("order")
        first = pair.get("first_group")
        if not (isinstance(order, list) and len(order) == 2
                and set(order) == set(GROUPS)):
            orders_valid = False
            first_groups.append(None)
        else:
            if first != order[0] or first not in GROUPS:
                orders_valid = False
            first_groups.append(first)
        runs = pair.get("runs")
        if not (isinstance(runs, dict) and set(runs) == set(GROUPS)
                and all(_valid_run(runs.get(group)) for group in GROUPS)):
            runs_valid = False
    alternating = (
        len(first_groups) >= 2
        and all(
            isinstance(left, str) and isinstance(right, str) and left != right
            for left, right in zip(first_groups, first_groups[1:]))
    )
    return {
        "measurement_pair_count_is_ten": count_ok,
        "measurement_pairs_numbered_in_order": numbered,
        "measurement_pair_orders_valid": orders_valid,
        "measurement_adjacent_pairs_alternate_first_group": alternating,
        "measurement_pair_runs_valid": runs_valid,
    }


def _summary_checks(measurement):
    pairs = measurement.get("pairs")
    try:
        recomputed_differences = paired_differences(pairs)
        recomputed_summary = summarize_pairs(pairs)
    except (KeyError, TypeError, ValueError):
        return {
            "pairwise_differences_match_runs": False,
            "summary_recomputable_from_pairs": False,
        }
    return {
        "pairwise_differences_match_runs": _values_match(
            measurement.get("paired_differences"), recomputed_differences),
        "summary_recomputable_from_pairs": _values_match(
            measurement.get("summary"), recomputed_summary),
        "measurement_stages_recorded": (
            measurement.get("stages") == list(DURATION_STAGES)),
    }


def _counts_match_verified_groups(pairs, warmup, pruning_comparison):
    groups = dict_or_empty(dict_or_empty(pruning_comparison).get("groups"))
    expected = {}
    for group in GROUPS:
        counts = dict_or_empty(dict_or_empty(groups.get(group)).get(
            "enumeration")).get("counts")
        if not isinstance(counts, dict) or not all(
                type(counts.get(field)) is int for field in COUNT_FIELDS):
            return False
        expected[group] = {
            field: counts[field] for field in COUNT_FIELDS}
    observed = []
    if isinstance(warmup, dict) and isinstance(warmup.get("runs"), dict):
        observed.extend(
            (group, warmup["runs"].get(group)) for group in GROUPS)
    else:
        return False
    if not isinstance(pairs, list):
        return False
    for pair in pairs:
        runs = dict_or_empty(pair).get("runs")
        if not isinstance(runs, dict):
            return False
        observed.extend((group, runs.get(group)) for group in GROUPS)
    return all(
        isinstance(run, dict) and run.get("counts") == expected[group]
        for group, run in observed)


def measurement_checks(result):
    measurement = dict_or_empty(result.get("measurement"))
    verification = dict_or_empty(result.get("verification"))
    pruning_comparison = verification.get("pruning_comparison")
    checks = {
        "measurement_warmup_runs_valid": _warmup_checks(
            measurement.get("warmup")),
    }
    checks.update(_pair_checks(measurement.get("pairs")))
    checks.update(_summary_checks(measurement))
    checks["measurement_counts_match_verified_groups"] = (
        _counts_match_verified_groups(
            measurement.get("pairs"), measurement.get("warmup"),
            pruning_comparison))
    return checks
