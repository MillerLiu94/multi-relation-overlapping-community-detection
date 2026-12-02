"""Find overlapping person communities from non-frequency-weighted distances."""
from itertools import combinations_with_replacement

from .distance import reciprocal_weighted_distance
from .maximal_cliques import cluster_distances
from .rca_input import prepare_binary_rca_input


def detect_communities(analysis, selected_types, threshold, minimum_size,
                       distance_mode="reciprocal_sum_of_established_type_weights"):
    if distance_mode not in {
        "single_type_unit", "reciprocal_established_type_count",
        "reciprocal_sum_of_established_type_weights",
    }:
        raise ValueError("不支援的關係距離模式。")
    handoff = prepare_binary_rca_input(analysis, selected_types)
    kinds = handoff["selected_types"]
    binary = handoff["binary_relations"]
    people = sorted(binary["people"])
    reasons = {row["type"]: row["reason"] for row in handoff["insufficient_types"]}
    weights = analysis["weight_profile"]["weights"]
    established = {
        (kind, tuple(sorted(pair))): []
        for kind, pairs in binary["pairs"].items() for pair in pairs
    }
    for row in analysis["relationships"]:
        key = row["type"], tuple(sorted(person["id"] for person in row["people"]))
        if key in established:
            established[key].extend(row["evidence"])

    results, missing = [], []
    positions = {person: index for index, person in enumerate(people)}
    matrix = [[None for _ in people] for _ in people]
    for first, second in combinations_with_replacement(people, 2):
        row = _pair_distance((first, second), kinds, established, reasons, weights,
                             distance_mode)
        results.append(row)
        missing.extend({"people": row["people"], **detail} for detail in row["missing"])
        i, j = positions[first], positions[second]
        matrix[i][j] = matrix[j][i] = row["distance"]

    edge_count, communities, overlapping = cluster_distances(
        people, matrix, threshold, minimum_size, missing)
    return {
        "format_version": 1,
        "dataset_id": handoff["dataset_id"],
        "data_version": handoff["data_version"],
        "weight_profile": analysis["weight_profile"],
        "selected_types": kinds,
        "distance_mode": distance_mode,
        "threshold": threshold,
        "minimum_size": minimum_size,
        "status": "insufficient_data" if missing else "complete",
        "people": people,
        "distance_matrix": matrix,
        "results": results,
        "missing": missing,
        "retained_edge_count": edge_count,
        "communities": communities,
        "overlapping_members": overlapping,
    }


def _pair_distance(pair, kinds, established, reasons, weights, distance_mode):
    row = {"people": list(pair), "types": [], "missing": []}
    if pair[0] == pair[1]:
        return {**row, "status": "self", "distance": 0}

    contributions = []
    for kind in kinds:
        key = kind, pair
        relation = {"type": kind, "status": "not_established"}
        if key in established:
            relation.update(status="established", evidence=established[key])
            contributions.append(1 if distance_mode != "reciprocal_sum_of_established_type_weights"
                                 else weights[kind])
        elif kind in reasons:
            relation["status"] = "unknown"
            row["missing"].append({"type": kind, "information": "pair_interpretation", "reason": reasons[kind]})
        row["types"].append(relation)

    if row["missing"]:
        return {**row, "status": "insufficient_data", "distance": None}
    if not contributions:
        return {**row, "status": "no_direct_relationship", "distance": "infinity"}
    distance = (1 if distance_mode == "single_type_unit" else
                1 / len(contributions) if distance_mode == "reciprocal_established_type_count"
                else reciprocal_weighted_distance([(weight, 1) for weight in contributions]))
    return {**row, "status": "calculated", "distance": distance}
