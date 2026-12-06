"""Shared date and person-pair validation helpers."""
from datetime import date
from urllib.parse import urlsplit


def parse_day(value, location):
    try:
        parsed = date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError as error:
        raise ValueError(f"{location} 必須是有效的 YYYY-MM-DD 日期。") from error
    if parsed is None or parsed.isoformat() != value:
        raise ValueError(f"{location} 必須是有效的 YYYY-MM-DD 日期。")
    return parsed


def validate_pair(value, people, location):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{location} 必須包含兩個不同人物 URI。")
    first, second = value
    if (not _is_uri(first) or not _is_uri(second) or first == second
            or first not in people or second not in people):
        raise ValueError(f"{location} 必須引用快照中的兩位不同人物 URI。")
    return tuple(sorted((first, second)))


def _is_uri(value):
    if not isinstance(value, str):
        return False
    try:
        return bool(urlsplit(value).scheme)
    except ValueError:
        return False
