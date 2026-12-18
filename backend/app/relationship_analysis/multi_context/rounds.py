"""三類別逐輪同步縮放、固定點判定、候選抽取與輪數上限。"""
from .candidates import (
    CANDIDATE_RULE, FIXED_POINT_CANDIDATE_LABEL, ROUND1_CANDIDATE_LABEL,
    select_candidates,
)
from .definitions import normalize_selection, present_categories
from .handoff_resolve import resolve_handoffs
from .round_columns import merge_columns, scale_aliases
from .round_contexts import (
    build_round_context, build_round_lattice, columns_signature,
    lattice_signature,
)
from .round_results import (
    FixedPointState, candidate_fields, incomplete_result,
    readings_for_round, result_payload,
)
from .snapshot import SCALING_RULE


def _base_result(snapshot, resolution, minimum_size, max_rounds):
    return {
        "format_version": 1,
        "dataset_id": snapshot["dataset_id"],
        "data_version": snapshot["data_version"],
        "inference_source": snapshot.get("inference_source"),
        "objects": snapshot["objects"],
        "formal_contexts": snapshot["contexts"],
        "initial_lattices": snapshot["initial_lattices"],
        "initial_lattice_id": snapshot.get("initial_lattice_id"),
        "minimum_size": minimum_size, "max_rounds": max_rounds,
        "scaling_rule": SCALING_RULE,
        "round_scaling_rule": "synchronous_previous_round_until_fixed_point",
        "candidate_rule": CANDIDATE_RULE,
        "candidate_label": FIXED_POINT_CANDIDATE_LABEL,
        "round1_candidate_label": ROUND1_CANDIDATE_LABEL,
        "selected_directions": resolution["selected_directions"],
        "pair_versions": resolution["pair_versions"],
        "diagnostics": resolution["diagnostics"],
        "reason": resolution["reason"],
    }


def _build_round(snapshot, resolved, previous_lattices, accumulated,
                 categories, round_number):
    active, read_ids = scale_aliases(
        snapshot, resolved, previous_lattices, accumulated, round_number)
    columns_by_category, alias_index = merge_columns(
        snapshot, active, categories)
    contexts = {
        category: build_round_context(
            snapshot, category, columns_by_category[category])
        for category in categories
    }
    lattices = {
        category: build_round_lattice(
            snapshot, category, contexts[category],
            previous_lattices[category], round_number)
        for category in categories
    }
    same_lattices = all(
        lattice_signature(lattices[category])
        == lattice_signature(previous_lattices[category])
        for category in categories)
    current_columns = columns_signature(contexts, categories)
    new_aliases = sorted(
        (alias for alias in alias_index.values()
         if alias["first_round"] == round_number),
        key=lambda alias: alias["alias_id"])
    record = {
        "round": round_number, "input_round": round_number - 1,
        "input_lattice_ids": {
            category: previous_lattices[category]["id"]
            for category in categories},
        "input_lattice_versions": {
            category: previous_lattices[category]["version"]
            for category in categories},
        "lattice_ids": {
            category: lattices[category]["id"] for category in categories},
        "lattice_versions": {
            category: lattices[category]["version"]
            for category in categories},
        "contexts": contexts, "lattices": lattices,
        "aliases": sorted(alias_index.values(),
                          key=lambda alias: alias["alias_id"]),
        "alias_index": alias_index, "new_aliases": new_aliases,
        "new_alias_ids": [alias["alias_id"] for alias in new_aliases],
        "alias_readings": readings_for_round(
            read_ids, alias_index, round_number),
    }
    return active, record, lattices, current_columns, same_lattices


def run_rounds(snapshot, handoff, selection, minimum_size=3, max_rounds=5,
               stop_on_fixed_point=True):
    if type(minimum_size) is not int or minimum_size < 1:
        raise ValueError("最小群規模必須是正整數。")
    if type(max_rounds) is not int or max_rounds < 1:
        raise ValueError("輪數上限必須是正整數。")
    normalized = normalize_selection(selection)
    resolution = resolve_handoffs(handoff, snapshot["objects"], normalized)
    categories = present_categories(snapshot["objects"])
    base = _base_result(snapshot, resolution, minimum_size, max_rounds)
    if not resolution["complete"]:
        return incomplete_result(base, max_rounds, resolution)

    previous_lattices = snapshot["initial_lattices"]
    previous_columns = {category: [] for category in categories}
    accumulated = {}
    rounds = []
    fixed_state = FixedPointState()
    for round_number in range(1, max_rounds + 1):
        active, record, lattices, current_columns, same_lattices = _build_round(
            snapshot, resolution["resolved"], previous_lattices,
            accumulated, categories, round_number)
        same_columns = current_columns == previous_columns
        is_fixed = same_lattices and same_columns
        new_columns = {}
        for category in categories:
            previous_sets = set(previous_columns[category])
            new_columns[category] = [
                column for column in record["contexts"][category]["relational_columns"]
                if tuple(sorted(column["objects"])) not in previous_sets]
        record["new_columns"] = new_columns
        record["new_column_ids"] = {
            category: [column["column_id"] for column in columns]
            for category, columns in new_columns.items()}
        record["comparison_with_previous"] = {
            "same_lattices": same_lattices,
            "same_relational_columns": same_columns,
        }
        record["fixed_point_detected"] = is_fixed
        if round_number == 1:
            round1_info = select_candidates(
                lattices["people"]["concepts"],
                len(snapshot["objects"]["people"]), minimum_size,
                record["contexts"]["people"]["relational_columns"])
            record.update(candidate_fields(round1_info))
        if is_fixed:
            info = select_candidates(
                lattices["people"]["concepts"],
                len(snapshot["objects"]["people"]), minimum_size,
                record["contexts"]["people"]["relational_columns"],
                candidate_label=FIXED_POINT_CANDIDATE_LABEL,
                comparison_candidate=False, fixed_point_candidate=True)
            record.update({
                "fixed_point_candidates": info["candidates"],
                "fixed_point_excluded_concepts": info["excluded_concepts"],
                "fixed_point_diagnostics": info["diagnostics"],
                "fixed_point_candidate_label": info["candidate_label"],
            })
            if fixed_state.round is None:
                fixed_state.round = round_number
                fixed_state.lattices = lattices
                fixed_state.new_aliases = record["new_aliases"]
                fixed_state.info = info
        rounds.append(record)
        previous_lattices = lattices
        previous_columns = current_columns
        accumulated = active
        if is_fixed and stop_on_fixed_point:
            break
    return result_payload(base, rounds, fixed_state, max_rounds)
