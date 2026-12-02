"""Score saved community covers and compare overlapping memberships."""
from math import log2

from .maximal_cliques import overlapping_members


def _entropy_part(count, population):
    return 0 if count == 0 else -count * log2(count / population)


def _conditional(first, second, population):
    both_out = population - len(first | second)
    a, b = both_out, len(second - first)
    c, d = len(first - second), len(first & second)
    joint = sum(_entropy_part(value, population) for value in (a, b, c, d))
    result = joint - _entropy_part(b + d, population) - _entropy_part(a + c, population)
    if _entropy_part(a, population) + _entropy_part(d, population) >= (
            _entropy_part(b, population) + _entropy_part(c, population)):
        return max(0, result)
    return _entropy_part(c + d, population) + _entropy_part(a + b, population)


def _cover_entropy(cover, population):
    return sum(_entropy_part(len(group), population)
               + _entropy_part(population - len(group), population) for group in cover)


def _unique_groups(cover):
    return list(dict.fromkeys(frozenset(group) for group in cover))


def onmi_max(expected, found, people):
    """McDaid–Greene–Hurley NMI_max over a fixed shared population."""
    expected, found = _unique_groups(expected), _unique_groups(found)
    if set(expected) == set(found):
        return 1.0
    population = len(people)
    if not population:
        return 0.0

    def cover_conditional(left, right):
        return sum(min((_conditional(group, target, population) for target in right),
                       default=_cover_entropy([group], population)) for group in left)

    entropy_expected = _cover_entropy(expected, population)
    entropy_found = _cover_entropy(found, population)
    conditional_expected = cover_conditional(expected, found)
    conditional_found = cover_conditional(found, expected)
    information = 0.5 * (entropy_expected - conditional_expected
                         + entropy_found - conditional_found)
    denominator = max(entropy_expected, entropy_found)
    return min(1.0, max(0.0, information / denominator)) if denominator else 0.0


def _communities(result):
    return [group["people"] if isinstance(group, dict) else group
            for group in result["communities"]]


def evaluate_run(record, expected):
    expected = _unique_groups(expected)
    expected_overlap = set(overlapping_members(expected))
    mode = record.get("config", {}).get("mode")
    output = []
    for index, result in enumerate(record["results"]):
        identity = {"threshold": result.get("threshold", result.get("e4_threshold")),
                    "status": result.get("status")}
        if mode == "E1":
            identity["experiment_type"] = result["experiment_type"]
        if result.get("status") != "complete" or result.get("communities") is None:
            output.append({**identity, "onmi_max": None, "overlap": None})
            continue
        population_result = record["e4_results"][index] if mode == "E5" else result
        people = population_result["people"]
        found = _unique_groups(_communities(result))
        actual_overlap = set(overlapping_members(found))
        output.append({
            **identity,
            "onmi_max": onmi_max(expected, found, people),
            "overlap": {
                "correct": sorted(actual_overlap & expected_overlap),
                "missed": sorted(expected_overlap - actual_overlap),
                "false_positive": sorted(actual_overlap - expected_overlap),
            },
        })
    return output
