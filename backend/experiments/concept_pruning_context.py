"""封存縮放後脈絡的讀寫、驗證與檔案識別。"""
import hashlib
import json
from pathlib import Path

from _locations import ROOT

CONTEXT_FORMAT_VERSION = 1
CONTEXT_FILENAME = "context.json"


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def display_path(path):
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(ROOT).as_posix()
    except ValueError:
        return resolved.as_posix()


def _strings(value, label):
    if (not isinstance(value, list) or not value
            or any(not isinstance(item, str) or not item for item in value)):
        raise ValueError(f"{label} 必須是非空字串清單。")
    if len(set(value)) != len(value):
        raise ValueError(f"{label} 不可重複。")


def _matrix(context):
    matrix = context.get("matrix")
    if not isinstance(matrix, dict):
        raise ValueError("封存脈絡缺少 matrix。")
    people, columns = matrix.get("people"), matrix.get("columns")
    _strings(people, "matrix.people")
    _strings(columns, "matrix.columns")
    values = matrix.get("values")
    if (not isinstance(values, list) or len(values) != len(people)
            or any(not isinstance(row, list) or len(row) != len(columns) for row in values)):
        raise ValueError("matrix.values 形狀與人物或欄位不一致。")
    if any(type(value) is not int or value not in (0, 1)
           for row in values for value in row):
        raise ValueError("matrix.values 只接受整數 0 與 1。")
    original = matrix.get("original_attributes")
    if not isinstance(original, dict):
        raise ValueError("封存脈絡缺少原有屬性。")
    original_columns = original.get("columns")
    _strings(original_columns, "original_attributes.columns")
    if columns[:len(original_columns)] != original_columns:
        raise ValueError("原有屬性欄位必須是完整矩陣欄位的前綴。")
    by_person = original.get("by_person")
    if not isinstance(by_person, dict) or set(by_person) != set(people):
        raise ValueError("原有屬性必須涵蓋全部人物。")
    for row, uri in zip(values, people):
        expected = [column for column, value in zip(original_columns, row) if value]
        if by_person[uri] != expected:
            raise ValueError(f"人物 {uri} 的原有屬性與矩陣不一致。")
    attributes = matrix.get("relation_attributes")
    if not isinstance(attributes, list) or len(attributes) != len(columns) - len(original_columns):
        raise ValueError("關係屬性數量與矩陣欄位不一致。")
    for offset, attribute in enumerate(attributes):
        if not isinstance(attribute, dict) or attribute.get("id") != columns[len(original_columns) + offset]:
            raise ValueError("關係屬性順序與矩陣欄位不一致。")
        if not isinstance(attribute.get("supporting_pairs"), list):
            raise ValueError("關係屬性缺少支持配對。")
        expected = {people[index] for index, row in enumerate(values)
                    if row[len(original_columns) + offset]}
        if set(attribute.get("objects", [])) != expected:
            raise ValueError("關係屬性的符合人物與矩陣不一致。")


def _distance(context):
    distance = context.get("distance")
    if not isinstance(distance, dict):
        raise ValueError("封存脈絡缺少 distance。")
    people, matrix = distance.get("people"), distance.get("matrix")
    _strings(people, "distance.people")
    if set(people) != set(context["matrix"]["people"]):
        raise ValueError("distance.people 與矩陣人物不一致。")
    if (not isinstance(matrix, list) or len(matrix) != len(people)
            or any(not isinstance(row, list) or len(row) != len(people) for row in matrix)):
        raise ValueError("distance.matrix 形狀與人物順序不一致。")
    for row in matrix:
        for value in row:
            valid_number = (isinstance(value, (int, float)) and not isinstance(value, bool))
            if not valid_number and value != "infinity":
                raise ValueError("distance.matrix 只接受有限數值或 infinity。")
    for field in ("threshold", "minimum_size", "selected_types", "weights",
                  "algorithm_version", "retained_edge_count", "e4_communities"):
        if field not in distance:
            raise ValueError(f"distance 缺少 {field}。")
    if not isinstance(distance["algorithm_version"], str) or not distance["algorithm_version"]:
        raise ValueError("distance.algorithm_version 必須是非空字串。")


def validate_context(context):
    if not isinstance(context, dict) or context.get("format_version") != CONTEXT_FORMAT_VERSION:
        raise ValueError("封存脈絡格式版本不相容。")
    for field in ("dataset_id", "data_version", "source", "formal_e5_baseline", "settings"):
        if field not in context:
            raise ValueError(f"封存脈絡缺少 {field}。")
    _matrix(context)
    _distance(context)
    settings = context["settings"]
    if (not isinstance(settings, dict) or not isinstance(settings.get("support_threshold"), int)
            or not isinstance(settings.get("enumerator_version"), str)
            or not isinstance(settings.get("pruning"), dict)
            or not isinstance(settings["pruning"].get("enabled"), bool)):
        raise ValueError("封存脈絡的 settings 不完整。")
    return context


def save_context(path, context):
    validate_context(context)
    write_json(path, context)


def load_context(path):
    return validate_context(read_json(path))
