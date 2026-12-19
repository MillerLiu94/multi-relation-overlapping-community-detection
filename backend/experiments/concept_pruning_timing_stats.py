"""成對耗時差、四分位數與統計摘要的重算。"""
import math

DURATION_STAGES = (
    "concept_generation",
    "candidate_filtering",
    "clustering",
    "total",
)
DIFFERENCE_RULE = "unpruned_minus_pruned"
UNIT = "seconds"
QUANTILE_METHOD = "linear_interpolation_inclusive"


def quantile(values, fraction):
    ordered = sorted(values)
    if not ordered:
        raise ValueError("四分位數需要至少一筆數值。")
    position = (len(ordered) - 1) * fraction
    lower = math.floor(position)
    upper = math.ceil(position)
    return ordered[lower] + (
        ordered[upper] - ordered[lower]) * (position - lower)


def paired_differences(pairs):
    rows = []
    for pair in pairs:
        runs = pair["runs"]
        differences = {}
        for stage in DURATION_STAGES:
            differences[stage] = (
                runs["unpruned"]["durations"][stage]
                - runs["pruned"]["durations"][stage])
        rows.append({"pair": pair.get("pair"), "differences": differences})
    return rows


def summarize_pairs(pairs):
    differences = paired_differences(pairs)
    stages = {}
    for stage in DURATION_STAGES:
        values = [row["differences"][stage] for row in differences]
        q1 = quantile(values, 0.25)
        median = quantile(values, 0.5)
        q3 = quantile(values, 0.75)
        stages[stage] = {
            "median": median,
            "q1": q1,
            "q3": q3,
            "iqr": q3 - q1,
        }
    return {
        "difference_rule": DIFFERENCE_RULE,
        "unit": UNIT,
        "sample_count": len(pairs),
        "quantile_method": QUANTILE_METHOD,
        "stages": stages,
    }
