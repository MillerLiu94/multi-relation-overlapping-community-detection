"""Validate interaction records against an exact snapshot's people."""
from ..relationship_analysis.catalog import RELATION_TYPES
from .common import parse_day, validate_pair
from .coverage import normalize_coverage

def normalize_payload(payload, people):
    if not isinstance(payload, dict):
        raise ValueError("互動事件資料必須是 JSON 物件。")
    version = payload.get("data_version")
    if not isinstance(version, str):
        raise ValueError("data_version 必須指定確切 RDF 快照版本。")
    period = payload.get("event_period")
    if not isinstance(period, dict):
        raise ValueError("event_period 必須包含起訖日期。")
    start = parse_day(period.get("start_date"), "event_period.start_date")
    end = parse_day(period.get("end_date"), "event_period.end_date")
    if end < start:
        raise ValueError("event_period 的起日不可晚於迄日。")
    normalized_period = {"start_date": start.isoformat(), "end_date": end.isoformat()}
    events = _normalize_events(payload.get("events"), people, start, end)
    coverage = normalize_coverage(payload.get("observation_coverage", {}), people,
                                  normalized_period)
    return {"data_version": version, "event_period": normalized_period,
            "observation_coverage": coverage, "events": events}


def _normalize_events(raw, people, start, end):
    if not isinstance(raw, list):
        raise ValueError("events 必須是互動事件清單。")
    by_id = {}
    for index, item in enumerate(raw):
        location = f"events[{index}]"
        if not isinstance(item, dict):
            raise ValueError(f"{location} 必須是物件。")
        identifier = item.get("event_id")
        if not isinstance(identifier, str) or not identifier.strip():
            raise ValueError(f"{location}.event_id 必須是非空識別碼。")
        day = parse_day(item.get("date"), f"{location}.date")
        if day < start or day > end:
            raise ValueError(f"{location}.date 必須位於事件資料期間內。")
        pair = validate_pair(item.get("people"), people, f"{location}.people")
        kind = item.get("primary_type")
        if not isinstance(kind, str) or kind not in RELATION_TYPES:
            raise ValueError(f"{location}.primary_type 必須是 R1–R4。")
        record = {"event_id": identifier, "date": day.isoformat(),
                  "people": list(pair), "primary_type": kind}
        previous = by_id.get(identifier)
        if previous and previous != record:
            changed = [key for key in ("date", "people", "primary_type")
                       if previous[key] != record[key]]
            raise ValueError(f"事件識別碼 {identifier} 有衝突欄位：{', '.join(changed)}。")
        by_id[identifier] = record
    return sorted(by_id.values(), key=lambda item: item["event_id"])
