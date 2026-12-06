"""Frequency-weighted threshold communities and reproducible event inputs."""
from .distance import count_events, reciprocal_weighted_distance
from .maximal_cliques import cluster_distances
from .rca_input import prepare_binary_rca_input


def detect_frequency_communities(analysis, selected_types, threshold, minimum_size, config,
                                observation=None):
    handoff = prepare_binary_rca_input(analysis, selected_types)
    binary = handoff["binary_relations"]
    kinds = handoff["selected_types"]
    events = (observation["frequencies"] if observation else
              count_events(config, set(binary["people"]), kinds))
    established = {kind: {tuple(sorted(pair)) for pair in binary["pairs"][kind]} for kind in kinds}
    unknown = {row["type"]: row["reason"] for row in handoff["insufficient_types"]}
    people = sorted(binary["people"])
    weights = analysis["weight_profile"]["weights"]
    coverage = observation["pair_coverage"] if observation else config["observation_coverage"]
    event_issues = observation["event_relationship_issues"] if observation else []
    matrix, rows, missing = _distances(people, kinds, established, unknown, events,
                                      coverage, weights, event_issues)
    edge_count, communities, overlapping = cluster_distances(
        people, matrix, threshold, minimum_size, missing)
    return {"format_version": 1, "experiment_type": "E4", "dataset_id": handoff["dataset_id"],
        "data_version": handoff["data_version"], "weight_profile": analysis["weight_profile"],
        "selected_types": kinds, "distance_mode": "frequency_weighted_reciprocal_sum_of_type_weights",
        "observation_period": observation["period"] if observation else config["observation_period"],
        "observation_coverage": (observation["observation_coverage"] if observation else
                                 config["observation_coverage"]), "threshold": threshold,
        "minimum_size": minimum_size, "status": "insufficient_data" if missing else "complete",
        "people": people, "distance_matrix": matrix, "results": rows, "missing": missing,
        "event_relationship_issues": event_issues,
        **({"interaction_data_version": observation["interaction_data_version"]}
           if observation else {}),
        "retained_edge_count": edge_count, "communities": communities,
        "overlapping_members": overlapping}


def _distances(people, kinds, established, unknown, events, coverage, weights,
               event_issues=()):
    rows, missing = [], []
    matrix = [[None] * len(people) for _ in people]
    conflicts = {(tuple(item["people"]), item["type"]): item for item in event_issues}
    for i, first in enumerate(people):
        for j in range(i, len(people)):
            second = people[j]
            row = {"people": [first, second], "types": [], "missing": []}
            if i == j:
                row.update(status="self", distance=0)
            else:
                contributions = []
                for kind in kinds:
                    pair = (first, second)
                    if pair in established[kind]:
                        complete = (coverage == "complete" if isinstance(coverage, str)
                                    else coverage.get(kind, {}).get(pair, False))
                        frequency = events[kind].get(pair, 0) if complete else None
                        if frequency is None:
                            detail = {"type": kind, "information": "complete_observation"}
                            row["missing"].append(detail)
                        else:
                            type_distance = 1 / (1 + frequency)
                            contributions.append((weights[kind], type_distance))
                        row["types"].append({"type": kind, "status": "established",
                            "frequency": frequency, "distance": (1 / (1 + frequency)) if frequency is not None else None,
                            "weight": weights[kind]})
                    elif kind in unknown:
                        row["types"].append({"type": kind, "status": "unknown"})
                        row["missing"].append({"type": kind, "information": "pair_interpretation",
                                               "reason": unknown[kind]})
                    else:
                        row["types"].append({"type": kind, "status": "not_established"})
                    conflict = conflicts.get((pair, kind))
                    if conflict:
                        detail = {"type": kind,
                                  "information": "event_without_established_relationship",
                                  "event_ids": conflict["event_ids"],
                                  "events": conflict["events"],
                                  "relationship_interpretation": conflict["relationship_interpretation"]}
                        row["missing"].append(detail)
                if row["missing"]:
                    row.update(status="insufficient_data", distance=None)
                    missing.extend({"people": row["people"], **detail} for detail in row["missing"])
                elif not contributions:
                    row.update(status="no_direct_relationship", distance="infinity")
                else:
                    row.update(status="calculated", distance=reciprocal_weighted_distance(contributions))
            rows.append(row)
            matrix[i][j] = matrix[j][i] = row["distance"]
    return matrix, rows, missing
