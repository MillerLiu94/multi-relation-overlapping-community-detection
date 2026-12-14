"""Frequency-weighted distance queries over published interaction versions."""
from datetime import date
from itertools import combinations_with_replacement

from ..interaction_data.coverage import period_is_complete
from ..interaction_data.store import load_version
from .catalog import RELATION_TYPES
from .distance import _distance, normalize_frequency_config
from .rca_input import prepare_binary_rca_input
from .weights import load_weights


def query_versioned_distance(store, dataset_id, payload):
    record = load_version(store, dataset_id, payload.get("interaction_data_version"))
    export = payload.get("analysis_export")
    if not isinstance(export, dict):
        raise ValueError("analysis_export 必須是關係分析匯出物件。")
    if export.get("dataset_id") != dataset_id or export.get("data_version") != record["data_version"]:
        raise ValueError("互動事件資料版本與分析匯出必須屬於同一份確切 RDF 快照。")
    period = normalize_frequency_config([], payload.get("start_date"),
                                       payload.get("end_date"), "unknown")["observation_period"]
    start, end = (date.fromisoformat(period[key]) for key in ("start_date", "end_date"))
    event_start = date.fromisoformat(record["event_period"]["start_date"])
    event_end = date.fromisoformat(record["event_period"]["end_date"])
    if start < event_start or end > event_end:
        raise ValueError("選定的觀察起訖必須位於互動事件資料期間內。")
    kinds = _selected_types(payload.get("selected_types"))
    handoff = prepare_binary_rca_input(export, kinds)
    binary = handoff["binary_relations"]
    weight_version = payload.get("weight_version")
    if weight_version is not None and not isinstance(weight_version, str):
        raise ValueError("weight_version 必須是權重版本識別碼。")
    weights = load_weights(store, weight_version)
    established = {kind: {tuple(sorted(pair)) for pair in binary["pairs"][kind]}
                   for kind in kinds}
    frequencies = _count(record["events"], kinds, start, end)
    coverage = _coverage(record, binary["people"], kinds, start, end)
    rows = [_distance(tuple(pair), kinds, established, binary, coverage,
                      frequencies, weights["weights"])
            for pair in combinations_with_replacement(sorted(binary["people"]), 2)]
    conflicts = _event_relationship_issues(record, kinds, start, end, established, binary)
    for row in rows:
        issue = next((item for item in conflicts if tuple(item["people"]) == tuple(row["people"])), None)
        if issue and issue["relationship_interpretation"] == "unknown":
            missing = list(row["missing"])
            detail = {"type": issue["type"],
                      "information": "event_without_established_relationship"}
            if detail not in missing:
                missing.append(detail)
            row.update(status="insufficient_data", status_label="資料不足", distance=None,
                       distance_display=None, missing=missing,
                       message="事件配對尚未確認具有此類關係。")
    return {
        "format_version": 1, "dataset_id": dataset_id,
        "data_version": record["data_version"],
        "interaction_data_version": record["id"], "weight_profile": weights,
        "selected_types": kinds, **({"selected_type": kinds[0]} if len(kinds) == 1 else {}),
        "observation_period": period,
        "observation_coverage": record["observation_coverage"],
        "event_relationship_issues": conflicts, "results": rows,
    }


def load_experiment_observation(store, dataset_id, analysis, version_id, period, kinds):
    """Load the exact event version and its pair-specific coverage for E4/E5."""
    record = load_version(store, dataset_id, version_id)
    if record.get("dataset_id") != dataset_id:
        raise ValueError("互動事件資料版本不屬於指定資料集。")
    if record.get("data_version") != analysis.get("data_version"):
        raise ValueError("互動事件資料版本與頻率實驗的 RDF 快照不相符。")
    if not isinstance(period, dict):
        raise ValueError("頻率實驗缺少保存的觀察起訖，無法重跑。")
    observation = normalize_frequency_config(
        [], period.get("start_date"), period.get("end_date"), "unknown")
    start, end = (date.fromisoformat(observation["observation_period"][key])
                  for key in ("start_date", "end_date"))
    event_start = date.fromisoformat(record["event_period"]["start_date"])
    event_end = date.fromisoformat(record["event_period"]["end_date"])
    if start < event_start or end > event_end:
        raise ValueError("選定的觀察起訖必須位於互動事件資料期間內。")
    handoff = prepare_binary_rca_input(analysis, list(RELATION_TYPES))
    binary = handoff["binary_relations"]
    kinds = list(dict.fromkeys(kinds))
    established = {kind: {tuple(sorted(pair)) for pair in binary["pairs"][kind]}
                   for kind in kinds}
    frequencies = _count(record["events"], kinds, start, end)
    coverage = _coverage(record, binary["people"], kinds, start, end)
    issues = _event_relationship_issues(record, kinds, start, end, established, binary)
    return {"interaction_data_version": record["id"],
            "period": observation["observation_period"],
            "event_period": record["event_period"],
            "observation_coverage": record["observation_coverage"],
            "frequencies": frequencies, "pair_coverage": coverage,
            "event_relationship_issues": issues}


def _selected_types(value):
    if (not isinstance(value, list) or not value
            or any(not isinstance(kind, str) or kind not in RELATION_TYPES for kind in value)):
        raise ValueError("請選擇一個以上有效的關係類型（R1–R4）。")
    return list(dict.fromkeys(value))


def _count(events, kinds, start, end):
    result = {kind: {} for kind in kinds}
    for event in events:
        day = date.fromisoformat(event["date"])
        if event["primary_type"] in result and start <= day <= end:
            pair = tuple(event["people"])
            result[event["primary_type"]][pair] = result[event["primary_type"]].get(pair, 0) + 1
    return result


def _coverage(record, people, kinds, start, end):
    pairs = [tuple(pair) for pair in combinations_with_replacement(sorted(people), 2)]
    return {kind: {pair: period_is_complete(record["observation_coverage"], pair,
                                             kind, start, end) for pair in pairs}
            for kind in kinds}


def _event_relationship_issues(record, kinds, start, end, established, binary):
    issues = {}
    for event in record["events"]:
        day, kind = date.fromisoformat(event["date"]), event["primary_type"]
        pair = tuple(event["people"])
        if kind not in kinds or not start <= day <= end or pair in established[kind]:
            continue
        key = pair, kind
        issue = issues.setdefault(key, {"people": list(pair), "type": kind,
            "event_ids": [], "relationship_interpretation":
                binary["absence_interpretation"][kind]})
        issue["event_ids"].append(event["event_id"])
        issue.setdefault("events", []).append(event)
    return list(issues.values())
