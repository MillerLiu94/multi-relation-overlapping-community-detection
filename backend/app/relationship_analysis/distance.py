"""Frequency-weighted distance queries over an analysis export."""
from datetime import date
from itertools import combinations_with_replacement
from math import isfinite

from .catalog import RELATION_TYPES
from .rca_input import prepare_binary_rca_input
from .weights import load_weights

OBSERVATION_STATES = {"complete", "partial", "unknown"}


def query_frequency_weighted_distance(store, payload):
    kinds = payload.get("selected_types")
    if kinds is None:
        kinds = [payload.get("selected_type")]
    if not isinstance(kinds, list) or not kinds or any(kind not in RELATION_TYPES for kind in kinds):
        raise ValueError("請選擇一個以上有效的關係類型（R1–R4）。")
    kinds = list(dict.fromkeys(kinds))
    observation = normalize_frequency_config(
        payload.get("events", []), payload.get("start_date"), payload.get("end_date"),
        payload.get("observation_coverage", "unknown"))

    handoff = prepare_binary_rca_input(payload.get("analysis_export", {}), kinds)
    binary = handoff["binary_relations"]
    profile = load_weights(store, payload.get("weight_version"))
    established = {kind: {tuple(sorted(pair)) for pair in binary["pairs"][kind]}
                   for kind in kinds}
    frequencies = count_events(observation, set(binary["people"]), kinds)
    coverage = observation["observation_coverage"]

    rows = [_distance(pair, kinds, established, binary, coverage, frequencies,
                      profile["weights"])
            for pair in combinations_with_replacement(sorted(binary["people"]), 2)]
    return {
        "format_version": 1,
        "dataset_id": handoff["dataset_id"],
        "data_version": handoff["data_version"],
        "weight_profile": profile,
        "selected_types": kinds,
        **({"selected_type": kinds[0]} if len(kinds) == 1 else {}),
        "observation_period": observation["observation_period"],
        "observation_coverage": coverage,
        "results": rows,
    }


def normalize_frequency_config(events, start_value, end_value, coverage):
    try:
        start, end = date.fromisoformat(start_value), date.fromisoformat(end_value)
    except (TypeError, ValueError) as error:
        raise ValueError("觀察期間必須使用有效的 YYYY-MM-DD 起訖日期。") from error
    if end < start:
        raise ValueError("觀察期間的起日不可晚於迄日。")
    if coverage not in OBSERVATION_STATES:
        raise ValueError("observation_coverage 必須為 complete、partial 或 unknown。")
    if not isinstance(events, list):
        raise ValueError("events 必須是互動事件清單。")
    return {"events": events, "observation_period": {
        "start_date": start.isoformat(), "end_date": end.isoformat()},
        "observation_coverage": coverage}


def count_events(observation, people, kinds):
    period = observation["observation_period"]
    start = date.fromisoformat(period["start_date"])
    end = date.fromisoformat(period["end_date"])
    counts = {kind: {} for kind in kinds}
    for event in observation["events"]:
        kind = event.get("primary_type") if isinstance(event, dict) else None
        if not isinstance(kind, str) or kind not in RELATION_TYPES:
            raise ValueError("每筆互動事件必須包含有效的 primary_type（R1–R4）。")
        pair = event.get("people")
        if (not isinstance(pair, list) or len(pair) != 2 or pair[0] == pair[1]
                or any(not isinstance(person, str) or person not in people for person in pair)):
            raise ValueError("互動事件必須引用分析匯出中的兩位不同人物。")
        try:
            event_date = date.fromisoformat(event.get("date"))
        except (TypeError, ValueError) as error:
            raise ValueError("每筆互動事件必須包含有效的 YYYY-MM-DD 日期。") from error
        if kind in counts and start <= event_date <= end:
            pair_key = tuple(sorted(pair))
            counts[kind][pair_key] = counts[kind].get(pair_key, 0) + 1
    return counts


def reciprocal_weighted_distance(weight_and_distance):
    total = sum(weight / distance for weight, distance in weight_and_distance)
    if isfinite(total):
        result = 1 / total
    else:
        largest = max(weight for weight, _ in weight_and_distance)
        scaled = sum((weight / largest) / distance for weight, distance in weight_and_distance)
        result = (1 / scaled) / largest
    if not isfinite(result):
        raise ValueError("配對距離超出可表示的有限數值範圍，請調高關係權重。")
    return result


def symmetric_distance_matrix(people, pair_results):
    positions = {person: index for index, person in enumerate(people)}
    matrix = [[None] * len(people) for _ in people]
    for row in pair_results:
        first, second = row["people"]
        i, j = positions[first], positions[second]
        matrix[i][j] = matrix[j][i] = row["distance"]
    return matrix


def _distance(pair, kinds, established, binary, coverage, frequencies, weights):
    if pair[0] == pair[1]:
        return _row(pair, "self", 0, "自身距離為 0。")
    types, missing, contributions = [], [], []
    established_count = 0
    for kind in kinds:
        if pair not in established[kind]:
            if binary["absence_interpretation"][kind] == "unknown":
                missing.append({"type": kind, "information": "pair_interpretation"})
            continue
        established_count += 1
        complete = (coverage == "complete" if isinstance(coverage, str)
                    else coverage.get(kind, {}).get(pair, False))
        frequency = frequencies[kind].get(pair, 0) if complete else None
        distance = 1 / (1 + frequency) if frequency is not None else None
        absent = None if distance is not None else "complete_observation"
        types.append({"type": kind, "frequency": frequency, "distance": distance,
                      "weight": weights[kind],
                      "weighted_distance": distance / weights[kind] if distance else None,
                      "missing": absent})
        if distance is None:
            missing.append({"type": kind, "information": absent})
        else:
            contributions.append((weights[kind], distance))
    if missing:
        status, total, label = "insufficient_data", None, "資料不足"
    elif established_count == 0:
        status, total, label = "no_direct_relationship", "infinity", "無直接關係"
    else:
        status, total, label = "calculated", reciprocal_weighted_distance(contributions), "已計算"
    message = "；".join(f"{item['type']} 缺少{item['information']}" for item in missing)
    return _row(pair, status, total, message or label, types, missing, label)


def _row(pair, status, distance, message, types=None, missing=None, label=None):
    labels = {"self": "自身距離為 0", "no_direct_relationship": "無直接關係",
              "insufficient_data": "資料不足", "calculated": "已計算"}
    return {"people": list(pair), "status": status, "status_label": label or labels[status],
            "distance": distance,
            "distance_display": "∞" if distance == "infinity" else distance,
            "types": types or [], "missing": missing or [], "message": message}
