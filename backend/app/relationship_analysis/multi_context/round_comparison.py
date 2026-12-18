"""組裝第 1 輪與固定點的概念格、候選及來源對照。"""
from typing import NamedTuple

from .candidates import FIXED_POINT_CANDIDATE_LABEL, ROUND1_CANDIDATE_LABEL
from .comparison_candidates import (
    compare_round_candidates, not_comparable_candidates,
)
from .statuses import (
    COMPARABLE, COMPARABLE_LABEL, COMPLETE, FIXED_POINT, INPUT_INCOMPLETE,
    NOT_COMPARABLE, NOT_COMPARABLE_LABEL,
)


class SideState(NamedTuple):
    name: str
    label: str
    candidate_label: str
    status: str
    status_label: str


def _basis(base):
    return {
        "dataset_id": base["dataset_id"],
        "data_version": base["data_version"],
        "inference_source": base.get("inference_source"),
        "objects": base["objects"],
        "initial_lattice_id": base.get("initial_lattice_id"),
        "initial_lattices": base["initial_lattices"],
        "selected_directions": base["selected_directions"],
        "pair_versions": base["pair_versions"],
        "candidate_rule": base["candidate_rule"],
        "minimum_size": base["minimum_size"],
    }


def _sources(record):
    if record is None:
        return None
    return {
        "contexts": record.get("contexts"),
        "aliases": record.get("aliases"),
    }


def _side(state, record, candidates):
    return {
        "side": state.name, "label": state.label,
        "round": record["round"] if record else None,
        "status": state.status, "status_label": state.status_label,
        "candidate_label": state.candidate_label,
        "lattices": record["lattices"] if record else None,
        "input_lattice_versions": (
            record["input_lattice_versions"] if record else None),
        "lattice_versions": record["lattice_versions"] if record else None,
        "candidates": candidates,
        "sources": _sources(record),
    }


def _round1_side(record):
    if record is None:
        return _side(
            SideState(
                "round1", "第 1 輪", ROUND1_CANDIDATE_LABEL,
                INPUT_INCOMPLETE, "輸入不完整"),
            None, [])
    return _side(
        SideState(
            "round1", "第 1 輪", ROUND1_CANDIDATE_LABEL,
            COMPLETE, "已完成"),
        record, record["candidates"])


def _fixed_side(record, fixed_point):
    state = SideState(
        "fixed_point", "固定點", FIXED_POINT_CANDIDATE_LABEL,
        fixed_point["status"], fixed_point["status_label"])
    return _side(
        state, record, fixed_point["candidates"] if record else [])


def _round_diagnostic(record, index):
    comparison = record.get("comparison_with_previous") or {}
    return {
        "round": record["round"],
        "result_path": f"rounds/{index}",
        "input_lattice_ids": record.get("input_lattice_ids"),
        "input_lattice_versions": record["input_lattice_versions"],
        "lattice_versions": record["lattice_versions"],
        "same_lattices": comparison.get("same_lattices"),
        "same_relational_columns": comparison.get("same_relational_columns"),
        "fixed_point_detected": record["fixed_point_detected"],
        "new_alias_ids": record.get("new_alias_ids", []),
        "new_column_ids": record.get("new_column_ids", {}),
        "candidate_count": len(record.get("candidates", [])),
        "excluded_concept_count": len(record.get("excluded_concepts", [])),
    }


def _diagnostics(rounds, fixed_point, reason):
    return {
        "status": fixed_point["status"],
        "status_label": fixed_point["status_label"],
        "reason": reason,
        "rounds_executed": len(rounds),
        "source_path": "rounds",
        "rounds": [
            _round_diagnostic(record, index)
            for index, record in enumerate(rounds)],
    }


def build_round_comparison(base, rounds, fixed_point, status):
    round1_record = rounds[0] if rounds else None
    fixed_record = None
    if fixed_point.get("reached"):
        fixed_record = rounds[fixed_point["round"] - 1]
    comparable = status == FIXED_POINT
    reason = None if comparable else fixed_point.get("reason")
    if comparable:
        candidates = compare_round_candidates(
            round1_record["candidates"], fixed_point["candidates"])
        diagnostics = None
    else:
        candidates = not_comparable_candidates(
            round1_record["candidates"] if round1_record else [], reason)
        diagnostics = _diagnostics(rounds, fixed_point, reason)
    return {
        "format_version": 1,
        "status": COMPARABLE if comparable else NOT_COMPARABLE,
        "status_label": COMPARABLE_LABEL if comparable else NOT_COMPARABLE_LABEL,
        "comparable": comparable, "reason": reason,
        "basis": _basis(base),
        "round1": _round1_side(round1_record),
        "fixed_point": _fixed_side(fixed_record, fixed_point),
        "candidates": candidates,
        "diagnostics": diagnostics,
    }
