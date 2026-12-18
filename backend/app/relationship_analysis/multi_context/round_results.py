"""多輪結果的固定點、停止判定與逐輪讀取參照。"""
from dataclasses import dataclass

from .candidates import CANDIDATE_RULE, FIXED_POINT_CANDIDATE_LABEL
from .round_comparison import build_round_comparison
from .statuses import (
    FIXED_POINT, FIXED_POINT_LABEL, INPUT_INCOMPLETE, LIMIT_LABEL,
    LIMIT_REACHED,
)


@dataclass
class FixedPointState:
    round: int | None = None
    lattices: dict | None = None
    new_aliases: list | None = None
    info: dict | None = None

    @property
    def reached(self):
        return self.round is not None


def readings_for_round(read_ids, alias_index, round_number):
    readings = []
    for alias_id in read_ids:
        alias = alias_index[alias_id]
        reading = next(item for item in alias["readings"]
                       if item["round"] == round_number)
        readings.append({
            "alias_id": alias_id, "column_id": alias["column_id"],
            "objects": alias["objects"],
            "supporting_pairs_by_object": alias["supporting_pairs_by_object"],
            **reading,
        })
    return readings


def candidate_fields(info):
    return {
        "candidates": info["candidates"],
        "excluded_concepts": info["excluded_concepts"],
        "concept_diagnostics": info["diagnostics"],
        "candidate_label": info["candidate_label"],
        "candidate_rule": info["candidate_rule"],
    }


def fixed_point_payload(reached, stop_round, max_rounds, lattices,
                        new_aliases, info):
    if not reached:
        return {
            "reached": False, "status": LIMIT_REACHED,
            "status_label": LIMIT_LABEL, "round": None,
            "stop_round": stop_round, "max_rounds": max_rounds,
            "lattices": None, "new_aliases": [],
            "new_alias_ids": [], "candidates": [],
            "excluded_concepts": [], "concept_diagnostics": [],
            "candidate_label": FIXED_POINT_CANDIDATE_LABEL,
            "candidate_rule": CANDIDATE_RULE,
            "reason": f"已達輪數上限 {max_rounds}，仍未達固定點。",
        }
    return {
        "reached": True, "status": FIXED_POINT,
        "status_label": FIXED_POINT_LABEL, "round": stop_round,
        "stop_round": stop_round, "max_rounds": max_rounds,
        "lattices": lattices, "new_aliases": new_aliases,
        "new_alias_ids": [alias["alias_id"] for alias in new_aliases],
        "candidates": info["candidates"],
        "excluded_concepts": info["excluded_concepts"],
        "concept_diagnostics": info["diagnostics"],
        "candidate_label": info["candidate_label"],
        "candidate_rule": info["candidate_rule"],
    }


def result_payload(base, rounds, fixed_state, max_rounds):
    reached = fixed_state.reached
    fixed_point = fixed_point_payload(
        reached, fixed_state.round if reached else len(rounds), max_rounds,
        fixed_state.lattices, fixed_state.new_aliases or [], fixed_state.info)
    status = FIXED_POINT if reached else LIMIT_REACHED
    return {
        **base,
        "status": status,
        "status_label": FIXED_POINT_LABEL if reached else LIMIT_LABEL,
        "complete": True, "input_complete": True,
        "scaling_completed": True, "candidate_selection_completed": True,
        "rounds_executed": len(rounds),
        "round1": rounds[0], "rounds": rounds,
        "fixed_point": fixed_point,
        "fixed_point_reached": reached,
        "fixed_point_round": fixed_state.round if reached else None,
        "candidates": fixed_point["candidates"],
        "excluded_concepts": fixed_point["excluded_concepts"],
        "round1_candidates": rounds[0]["candidates"],
        "round_comparison": build_round_comparison(
            base, rounds, fixed_point, status),
    }


def incomplete_result(base, max_rounds, resolution):
    fixed = fixed_point_payload(False, 0, max_rounds, None, [], None)
    fixed.update({
        "status": INPUT_INCOMPLETE, "status_label": "輸入不完整",
        "reason": resolution["reason"],
    })
    return {
        **base, "status": INPUT_INCOMPLETE, "status_label": "輸入不完整",
        "complete": False, "input_complete": False,
        "scaling_completed": False, "candidate_selection_completed": False,
        "rounds_executed": 0, "round1": None, "rounds": [],
        "candidates": [], "excluded_concepts": [],
        "round1_candidates": [], "fixed_point": fixed,
        "fixed_point_reached": False, "fixed_point_round": None,
        "round_comparison": build_round_comparison(
            base, [], fixed, INPUT_INCOMPLETE),
    }
