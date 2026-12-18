"""解析三類別配對交接的範圍、逐對判讀與資料問題。"""
from urllib.parse import urlsplit


def is_uri(value):
    if not isinstance(value, str):
        return False
    try:
        return bool(urlsplit(value).scheme)
    except ValueError:
        return False


def merge_record(entry, record):
    """讓方向紀錄沿用關係層級的版本、涵蓋與缺席語意。"""
    base = {key: value for key, value in entry.items()
            if key not in ("forward", "reverse")}
    base.update(record)
    return base


def _scope(value, label):
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or any(not is_uri(item) for item in value):
        raise ValueError(f"{label} 必須是有效物件 URI 清單。")
    return sorted(set(value))


def parse_scopes(record, descriptor):
    if descriptor["symmetric"]:
        source = record.get("source_scope") if "source_scope" in record else record.get("scope")
        target = record.get("target_scope") if "target_scope" in record else record.get("scope")
    else:
        source, target = record.get("source_scope"), record.get("target_scope")
    return {
        "source_scope": _scope(source, "source_scope"),
        "target_scope": _scope(target, "target_scope"),
    }


def _value(raw):
    if type(raw) is int and raw in (0, 1):
        return raw
    if raw is None or raw == "unknown":
        return "unknown"
    raise ValueError(f"配對判讀值必須是 1、0 或 unknown：{raw!r}")


def parse_statuses(record, descriptor, expected_source, expected_target):
    source_set, target_set = set(expected_source), set(expected_target)
    symmetric = descriptor["symmetric"]
    target_statuses = {}

    def put(source, target, raw_value):
        if not is_uri(source) or not is_uri(target):
            raise ValueError("配對端點必須是有效物件 URI。")
        if source not in source_set or target not in target_set:
            raise ValueError(f"配對端點不在固定的{descriptor['relation_type']}物件範圍內。")
        value = _value(raw_value)
        if symmetric and source == target:
            if value == 0:
                return
            raise ValueError("人物間分析關係不得配對同一人物。")
        key = tuple(sorted((source, target))) if symmetric else (source, target)
        if key in target_statuses and target_statuses[key] != value:
            raise ValueError(f"配對 {list(key)} 具有互相衝突的判讀。")
        target_statuses[key] = value

    pairs = record.get("pairs")
    if pairs is not None:
        if not isinstance(pairs, list):
            raise ValueError("pairs 必須是配對清單。")
        for item in pairs:
            if not isinstance(item, (list, tuple)) or len(item) not in (2, 3):
                raise ValueError("pairs 的每筆配對必須是兩個端點或含判讀值的三元組。")
            put(item[0], item[1], 1 if len(item) == 2 else item[2])

    entries = record.get("entries")
    if entries is not None:
        if not isinstance(entries, list):
            raise ValueError("entries 必須是逐對判讀清單。")
        for item in entries:
            if isinstance(item, dict) and {"source", "target", "value"} <= item.keys():
                source, target, value = item["source"], item["target"], item["value"]
            elif isinstance(item, (list, tuple)) and len(item) == 3:
                source, target, value = item
            else:
                raise ValueError("entries 的每筆判讀必須包含來源、目標與判讀值。")
            put(source, target, value)

    matrix = record.get("matrix")
    if matrix is not None:
        scopes = parse_scopes(record, descriptor)
        source_scope, target_scope = scopes["source_scope"], scopes["target_scope"]
        if source_scope is None or target_scope is None:
            raise ValueError("matrix 需要同時提供 source_scope 與 target_scope。")
        if not isinstance(matrix, list) or len(matrix) != len(source_scope):
            raise ValueError("matrix 的列數必須與 source_scope 一致。")
        for row_index, row in enumerate(matrix):
            if not isinstance(row, list) or len(row) != len(target_scope):
                raise ValueError("matrix 的欄數必須與 target_scope 一致。")
            for column_index, value in enumerate(row):
                put(source_scope[row_index], target_scope[column_index], value)

    if not symmetric:
        return dict(target_statuses)
    expanded = {}
    for (first, second), value in target_statuses.items():
        expanded[(first, second)] = value
        expanded[(second, first)] = value
    return expanded


def parse_issues(record, descriptor):
    issues = record.get("issues", [])
    if issues is None:
        issues = []
    if not isinstance(issues, list):
        raise ValueError("issues 必須是清單。")
    labels = {descriptor["relation_type"], descriptor["direction_id"], descriptor["direction"]}
    affecting = []
    for issue in issues:
        if not isinstance(issue, dict):
            affecting.append(issue)
            continue
        affected = issue.get("affects")
        if not isinstance(affected, list) or labels & set(affected):
            affecting.append(issue)
    return issues, affecting


def parse_record(record, descriptor, expected_source, expected_target):
    if not isinstance(record, dict):
        raise ValueError("配對交接紀錄必須是 JSON 物件。")
    scopes = parse_scopes(record, descriptor)
    statuses = parse_statuses(record, descriptor, expected_source, expected_target)
    issues, affecting = parse_issues(record, descriptor)
    return {
        **scopes, "statuses": statuses,
        "coverage": record.get("coverage"),
        "absence_interpretation": record.get("absence_interpretation"),
        "issues": issues, "affecting_issues": affecting,
        "version": record.get("version"),
    }
