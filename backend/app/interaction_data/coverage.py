"""Normalize batch coverage and pair/type-specific observation exceptions."""
from datetime import timedelta

from ..relationship_analysis.catalog import RELATION_TYPES
from .common import parse_day, validate_pair


def normalize_coverage(raw, people, period):
    if not isinstance(raw, dict):
        raise ValueError("observation_coverage 必須是涵蓋宣告物件。")
    batch = raw.get("batch_declarations", [])
    exceptions = raw.get("exceptions", [])
    if not isinstance(batch, list) or not isinstance(exceptions, list):
        raise ValueError("涵蓋批次宣告與例外必須是清單。")
    batches = [_declaration(item, period, f"batch_declarations[{index}]")
               for index, item in enumerate(batch)]
    specific = [_exception(item, people, period, index)
                for index, item in enumerate(exceptions)]
    _reject_conflicts(specific)
    return {"batch_declarations": _merge_records(batches),
            "exceptions": _merge_exceptions(specific)}


def _declaration(item, period, path):
    if not isinstance(item, dict):
        raise ValueError(f"{path} 必須是物件。")
    if item.get("state", "complete") != "complete":
        raise ValueError(f"{path}.state 目前只接受 complete。")
    start, end = _range(item, period, path)
    return {"start_date": start.isoformat(), "end_date": end.isoformat()}


def _exception(item, people, period, index):
    path = f"exceptions[{index}]"
    if not isinstance(item, dict):
        raise ValueError(f"observation_coverage.{path} 必須是物件。")
    pair = validate_pair(item.get("people"), people, f"{path}.people")
    kind, state = item.get("type"), item.get("state")
    if not isinstance(kind, str) or kind not in RELATION_TYPES:
        raise ValueError(f"{path}.type 必須是 R1–R4。")
    if not isinstance(state, str) or state not in {"complete", "unknown"}:
        raise ValueError(f"{path}.state 必須是 complete 或 unknown。")
    start, end = _range(item, period, path)
    return {"people": list(pair), "type": kind, "state": state,
            "start_date": start.isoformat(), "end_date": end.isoformat()}


def _range(item, period, path):
    start = parse_day(item.get("start_date"), f"{path}.start_date")
    end = parse_day(item.get("end_date"), f"{path}.end_date")
    if end < start:
        raise ValueError(f"{path} 的起日不可晚於迄日。")
    first = parse_day(period["start_date"], "event_period.start_date")
    last = parse_day(period["end_date"], "event_period.end_date")
    if start < first or end > last:
        raise ValueError(f"{path} 必須位於事件資料期間內。")
    return start, end


def _reject_conflicts(items):
    grouped = {}
    for index, item in enumerate(items):
        key = (tuple(item["people"]), item["type"])
        for old_index, old in grouped.setdefault(key, []):
            overlaps = item["start_date"] <= old["end_date"] and old["start_date"] <= item["end_date"]
            if overlaps and item["state"] != old["state"]:
                start = max(item["start_date"], old["start_date"])
                end = min(item["end_date"], old["end_date"])
                raise ValueError(
                    f"觀察涵蓋例外衝突：exceptions[{old_index}] "
                    f"{old['start_date']}–{old['end_date']} 與 exceptions[{index}] "
                    f"{item['start_date']}–{item['end_date']}，配對 {key[0]}、類型 {key[1]}，"
                    f"重疊 {start}–{end}。")
        grouped[key].append((index, item))


def _merge_records(items):
    return [{"start_date": start.isoformat(), "end_date": end.isoformat()}
            for start, end in _merge_ranges(items)]


def _merge_ranges(items):
    ranges = sorted((parse_day(item["start_date"], "coverage.start_date"),
                     parse_day(item["end_date"], "coverage.end_date"))
                    for item in items)
    merged = []
    for start, end in ranges:
        if merged and (start <= merged[-1][1]
                       or start - merged[-1][1] <= timedelta(days=1)):
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def _merge_exceptions(items):
    groups = {}
    for item in items:
        key = (tuple(item["people"]), item["type"], item["state"])
        groups.setdefault(key, []).append(item)
    result = []
    for (pair, kind, state), records in sorted(groups.items()):
        for start, end in _merge_ranges(records):
            result.append({"people": list(pair), "type": kind, "state": state,
                           "start_date": start.isoformat(), "end_date": end.isoformat()})
    return result


def period_is_complete(coverage, pair, kind, start, end):
    matching = [item for item in coverage["exceptions"]
                if tuple(item["people"]) == pair and item["type"] == kind]
    complete = list(coverage["batch_declarations"])
    complete.extend(item for item in matching if item["state"] == "complete")
    unknown = [item for item in matching if item["state"] == "unknown"]
    spans = _merge_ranges(complete)
    for item in unknown:
        hole_start = parse_day(item["start_date"], "coverage.start_date")
        hole_end = parse_day(item["end_date"], "coverage.end_date")
        spans = _subtract(spans, hole_start, hole_end)
    return any(left <= start and right >= end for left, right in spans)


def _subtract(spans, hole_start, hole_end):
    result = []
    for start, end in spans:
        if hole_end < start or hole_start > end:
            result.append((start, end))
            continue
        if start < hole_start:
            result.append((start, hole_start - timedelta(days=1)))
        if hole_end < end:
            result.append((hole_end + timedelta(days=1), end))
    return result
