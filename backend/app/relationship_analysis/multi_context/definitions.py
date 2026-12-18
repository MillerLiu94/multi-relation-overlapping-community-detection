"""三類別物件、固定關係方向與選用設定的定義。"""
from ...generation.vocabulary import ENROLLED_IN, FOAF, TEACHES_COURSE
from ..catalog import RELATION_TYPES

CATEGORIES = ("people", "courses", "communities")
CATEGORY_LABELS = {"people": "人物", "courses": "課程", "communities": "社團"}


def present_categories(available):
    """依固定順序回傳 available 內存在的類別。"""
    return [category for category in CATEGORIES if category in available]
CROSS_RELATION_ORDER = ("enrollment", "teaching", "membership")
PERSON_RELATION_ORDER = tuple(RELATION_TYPES)
DIRECTION_ORDER = {"forward": 0, "reverse": 1, "both": 0}
DIRECTION_LABELS = {"forward": "正向", "reverse": "反向", "both": "雙向"}

CROSS_RELATIONS = {
    "enrollment": {
        "label": "選課關係", "predicate": str(ENROLLED_IN),
        "forward": ("people", "courses"), "reverse": ("courses", "people"),
    },
    "teaching": {
        "label": "授課關係", "predicate": str(TEACHES_COURSE),
        "forward": ("people", "courses"), "reverse": ("courses", "people"),
    },
    "membership": {
        "label": "社團成員關係", "predicate": str(FOAF.member),
        "forward": ("people", "communities"), "reverse": ("communities", "people"),
    },
}
PERSON_RELATIONS = {
    kind: {"label": label, "predicate": str(predicate)}
    for kind, (label, predicate) in RELATION_TYPES.items()
}


def direction_descriptor(relation_type, direction):
    if relation_type in CROSS_RELATIONS:
        if direction not in ("forward", "reverse"):
            raise ValueError(f"跨類別關係 {relation_type} 的方向必須是 forward 或 reverse。")
        spec = CROSS_RELATIONS[relation_type]
        source, target = spec[direction]
        label = (f"{spec['label']}／{DIRECTION_LABELS[direction]}"
                 f"（{CATEGORY_LABELS[source]}→{CATEGORY_LABELS[target]}）")
        return {
            "direction_id": f"{relation_type}:{direction}",
            "relation_type": relation_type, "direction": direction,
            "source_category": source, "target_category": target,
            "symmetric": False, "label": label,
            "predicate": spec["predicate"],
        }
    if relation_type in PERSON_RELATIONS:
        if direction != "both":
            raise ValueError(f"人物間分析關係 {relation_type} 固定展開雙向。")
        spec = PERSON_RELATIONS[relation_type]
        label = f"{spec['label']}／雙向（人物→人物）"
        return {
            "direction_id": f"{relation_type}:{direction}",
            "relation_type": relation_type, "direction": direction,
            "source_category": "people", "target_category": "people",
            "symmetric": True, "label": label,
            "predicate": spec["predicate"],
        }
    raise ValueError(f"未知的關係類型：{relation_type}")


def _direction_list(value, relation_type):
    if value is None or value is False:
        return []
    if value is True:
        return ["forward", "reverse"]
    if isinstance(value, str):
        if value in ("both", "forward", "reverse"):
            return ["forward", "reverse"] if value == "both" else [value]
        if value in ("", "none"):
            return []
        raise ValueError(f"{relation_type} 的方向無效：{value}")
    if isinstance(value, dict):
        selected = [name for name in ("forward", "reverse") if value.get(name)]
        unknown = set(value) - {"forward", "reverse"}
        if unknown:
            raise ValueError(f"{relation_type} 含有無效方向：{sorted(unknown)}")
        return selected
    if isinstance(value, (list, tuple)):
        selected = []
        for item in value:
            selected.extend(_direction_list(item, relation_type))
        return selected
    raise ValueError(f"{relation_type} 的方向設定無效。")


def normalize_selection(selection):
    if not isinstance(selection, dict):
        raise ValueError("關係選用設定必須是 JSON 物件。")
    chosen_cross = {}
    for key, value in selection.items():
        if key in CROSS_RELATIONS:
            chosen_cross[key] = _direction_list(value, key)
        elif key in PERSON_RELATION_ORDER:
            if value and (value not in (True, "both", ["both"])):
                raise ValueError(f"人物間分析關係 {key} 只支援雙向選用。")
        elif key == "person_relations":
            continue
        else:
            raise ValueError(f"未知的關係或設定欄位：{key}")
    selected = []
    cross = []
    for relation in CROSS_RELATION_ORDER:
        for direction in ("forward", "reverse"):
            if direction in chosen_cross.get(relation, []):
                cross.append((relation, direction))
                selected.append(direction_descriptor(relation, direction))
    people = selection.get("person_relations", [])
    if isinstance(people, str):
        people = [people]
    if not isinstance(people, list):
        raise ValueError("person_relations 必須是關係類型清單。")
    requested = set(people)
    requested.update(key for key in PERSON_RELATION_ORDER if selection.get(key))
    unknown = requested - set(PERSON_RELATION_ORDER)
    if unknown:
        raise ValueError(f"未知的人物間分析關係：{sorted(unknown)}")
    person_relations = []
    for relation in PERSON_RELATION_ORDER:
        if relation in requested:
            person_relations.append(relation)
            selected.append(direction_descriptor(relation, "both"))
    return {
        "cross": cross, "person_relations": person_relations,
        "selected_directions": selected,
    }


def alias_sort_key(descriptor, concept_id):
    relation = descriptor["relation_type"]
    if relation in CROSS_RELATION_ORDER:
        relation_index = CROSS_RELATION_ORDER.index(relation)
    else:
        relation_index = len(CROSS_RELATION_ORDER) + PERSON_RELATION_ORDER.index(relation)
    return (
        relation_index,
        DIRECTION_ORDER[descriptor["direction"]],
        CATEGORIES.index(descriptor["target_category"]),
        str(concept_id),
        descriptor["direction_id"],
    )
