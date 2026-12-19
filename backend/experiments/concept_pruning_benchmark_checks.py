"""較大合成計時脈絡的基準、低支持度概念與可剪分支驗收。"""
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


def _string_list(value):
    return (
        isinstance(value, list)
        and all(isinstance(item, str) and item for item in value)
        and len(set(value)) == len(value)
    )


def _closed_concept_support(matrix, concept):
    people = matrix.get("people")
    columns = matrix.get("columns")
    values = matrix.get("values")
    if (not isinstance(people, list) or not isinstance(columns, list)
            or not isinstance(values, list) or len(values) != len(people)
            or any(not isinstance(row, list) or len(row) != len(columns)
                   for row in values)):
        return None
    if not isinstance(concept, dict):
        return None
    extent = concept.get("extent")
    intent = concept.get("intent")
    if not _string_list(extent) or not _string_list(intent):
        return None
    positions = {column: index for index, column in enumerate(columns)}
    if any(attribute not in positions for attribute in intent):
        return None
    matching = [
        person for person, row in zip(people, values)
        if all(row[positions[attribute]] for attribute in intent)
    ]
    if set(matching) != set(extent):
        return None
    extent_set = set(extent)
    closure = [
        column for index, column in enumerate(columns)
        if all(row[index] for person, row in zip(people, values)
               if person in extent_set)
    ]
    if set(closure) != set(intent):
        return None
    return len(matching)


def _candidate_nonempty(candidate, people):
    if not isinstance(candidate, dict):
        return False
    members = candidate.get("people")
    return (
        _string_list(members)
        and bool(members)
        and set(members) <= set(people)
    )


def benchmark_baseline_checks(context, pipeline_result):
    context = dict_or_empty(context)
    matrix = dict_or_empty(context.get("matrix"))
    people = matrix.get("people")
    people = people if isinstance(people, list) else []
    threshold = dict_or_empty(context.get("distance")).get("minimum_size")
    valid_threshold = type(threshold) is int and threshold > 0
    concepts = _concepts(pipeline_result)
    candidates = _candidates(pipeline_result)
    supports = [
        _closed_concept_support(matrix, row) for row in concepts
    ] if valid_threshold else []
    low_support = [
        support for support in supports
        if support is not None and support < threshold
    ]
    return {
        "benchmark_context_larger_than_six_people": len(people) > 6,
        "benchmark_candidates_nonempty": bool(candidates) and all(
            _candidate_nonempty(row, people) for row in candidates),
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
