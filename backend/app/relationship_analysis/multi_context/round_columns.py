"""多輪累積關係別名、合併欄位與逐輪讀取紀錄。"""
from .definitions import alias_sort_key
from .versions import content_hash


def alias_identifier(relation, extent):
    return (f"{relation['relation_type']}:{relation['direction']}:"
            f"{relation['source_category']}->{relation['target_category']}:"
            + content_hash(extent)[:12])


def _reading(relation, target_lattice, concept, round_number):
    extent = sorted(concept["objects"])
    return {
        "round": round_number, "read_round": round_number - 1,
        "pair_version": relation["version"],
        "input_lattice_id": target_lattice["id"],
        "input_lattice_version": target_lattice["version"],
        "target_lattice": {
            "category": target_lattice["category"],
            "round": target_lattice["round"],
            "id": target_lattice["id"],
            "version": target_lattice["version"],
        },
        "target_concept": {
            "id": concept["id"], "extent": extent,
            "intent": list(concept["attributes"]),
        },
    }


def _support(relation, source_objects, extent):
    established = {tuple(pair) for pair in relation["established_pairs"]}
    support = {}
    for obj in source_objects:
        pairs = [[obj, target] for target in extent
                 if (obj, target) in established]
        if pairs:
            support[obj] = pairs
    return sorted(support), support


def _alias_record(relation, target_lattice, concept, source_objects,
                  round_number, old):
    extent = sorted(concept["objects"])
    matching, support = _support(relation, source_objects, extent)
    reading = _reading(relation, target_lattice, concept, round_number)
    alias_id = alias_identifier(relation, extent)
    readings = ([item for item in old["readings"]
                 if item["round"] != round_number] if old else [])
    readings.append(reading)
    return {
        "alias_id": alias_id,
        "relation_type": relation["relation_type"],
        "direction": relation["direction"],
        "direction_id": relation["direction_id"],
        "source_category": relation["source_category"],
        "target_category": relation["target_category"],
        "pair_version": relation["version"],
        "read_round": round_number - 1,
        "target_extent": extent,
        "target_concept": reading["target_concept"],
        "input_lattice_id": target_lattice["id"],
        "input_lattice_version": target_lattice["version"],
        "target_lattice": reading["target_lattice"],
        "objects": matching,
        "supporting_pairs": [
            pair for obj in matching for pair in support[obj]],
        "supporting_pairs_by_object": {
            obj: support[obj] for obj in matching},
        "first_round": old["first_round"] if old else round_number,
        "readings": readings,
    }


def scale_aliases(snapshot, resolved, previous_lattices,
                  accumulated, round_number):
    active = dict(accumulated)
    read_ids = []
    for relation in resolved:
        if not relation["complete"]:
            raise ValueError("仍有輸入不完整的關係方向，不得執行縮放。")
        target_category = relation["target_category"]
        if target_category not in previous_lattices:
            continue
        target_lattice = previous_lattices[target_category]
        source_objects = snapshot["objects"][relation["source_category"]]
        for concept in target_lattice["concepts"]:
            alias_id = alias_identifier(
                relation, sorted(concept["objects"]))
            record = _alias_record(
                relation, target_lattice, concept, source_objects,
                round_number, accumulated.get(alias_id))
            active[record["alias_id"]] = record
            read_ids.append(record["alias_id"])
    return active, read_ids


def _alias_order(alias):
    return (tuple(alias_sort_key(alias, tuple(alias["target_extent"]))),
            alias["alias_id"])


def _merged_columns(objects, aliases, original_columns):
    groups = {}
    for alias in aliases:
        groups.setdefault(tuple(alias["objects"]), []).append(alias)
    columns, used = [], set()
    for key in sorted(groups, key=lambda item: (len(item), item)):
        column_id = "relation:" + content_hash(list(key))[:16]
        while column_id in original_columns or column_id in used:
            column_id += "_"
        used.add(column_id)
        group = sorted(groups[key], key=_alias_order)
        object_set = set(key)
        columns.append({
            "column_id": column_id,
            "objects": list(key),
            "values": [int(obj in object_set) for obj in objects],
            "aliases": [{**alias, "column_id": column_id} for alias in group],
        })
    return columns


def merge_columns(snapshot, active_aliases, categories):
    columns_by_category = {}
    alias_index = {}
    for category in categories:
        aliases = [alias for alias in active_aliases.values()
                   if alias["source_category"] == category]
        columns = _merged_columns(
            snapshot["objects"][category], aliases,
            snapshot["contexts"][category]["columns"])
        columns_by_category[category] = columns
        for column in columns:
            for alias in column["aliases"]:
                alias_index[alias["alias_id"]] = alias
    return columns_by_category, alias_index
