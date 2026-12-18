"""從第 0 輪快照執行三類別同步關係縮放並合併關係欄。"""
from ...formal_contexts.tables import BinaryTable
from ...lattices.service import build
from .definitions import CATEGORIES, alias_sort_key
from .versions import content_hash, lattice_version


def _raw_attributes(snapshot, resolved):
    result = {category: [] for category in CATEGORIES}
    for relation in resolved:
        if not relation["complete"]:
            raise ValueError("仍有輸入不完整的關係方向，不得執行縮放。")
        source_category = relation["source_category"]
        target_category = relation["target_category"]
        target_lattice = snapshot["initial_lattices"][target_category]
        source_objects = snapshot["objects"][source_category]
        established = {tuple(pair) for pair in relation["established_pairs"]}
        for concept in target_lattice["concepts"]:
            extent = sorted(concept["objects"])
            support_by_object = {}
            for obj in source_objects:
                pairs = [[obj, target] for target in extent
                         if (obj, target) in established]
                if pairs:
                    support_by_object[obj] = pairs
            matching = sorted(support_by_object)
            alias_id = (
                f"{relation['relation_type']}:{relation['direction']}:"
                f"{source_category}->{target_category}:" + content_hash(extent)[:12])
            alias = {
                "alias_id": alias_id,
                "relation_type": relation["relation_type"],
                "direction": relation["direction"],
                "source_category": source_category,
                "target_category": target_category,
                "pair_version": relation["version"],
                "read_round": 0,
                "target_extent": extent,
                "target_concept": {
                    "id": concept["id"], "extent": extent,
                    "intent": list(concept["attributes"]),
                },
                "input_lattice_id": target_lattice["id"],
                "input_lattice_version": target_lattice["version"],
                "target_lattice": {
                    "category": target_category, "round": 0,
                    "id": target_lattice["id"],
                    "version": target_lattice["version"],
                },
                "objects": matching,
                "supporting_pairs": [
                    pair for obj in matching for pair in support_by_object[obj]],
                "supporting_pairs_by_object": {
                    obj: support_by_object[obj] for obj in matching},
            }
            result[source_category].append({
                "objects": matching, "alias": alias,
                "sort_key": alias_sort_key(relation, concept["id"]),
            })
    return result


def _merged_columns(objects, raw_entries, original_columns):
    entries = sorted(raw_entries, key=lambda item: item["sort_key"])
    groups = {}
    for entry in entries:
        groups.setdefault(tuple(entry["objects"]), []).append(entry)
    columns = []
    for key, group in groups.items():
        column_id = "relation:" + content_hash(list(key))[:16]
        while column_id in original_columns:
            column_id += "_"
        object_set = set(key)
        aliases = [{**entry["alias"], "column_id": column_id} for entry in group]
        columns.append({
            "column_id": column_id,
            "objects": list(key),
            "values": [int(obj in object_set) for obj in objects],
            "aliases": aliases,
        })
    return columns


def _context_and_lattice(snapshot, category, relational_columns):
    table = snapshot["contexts"][category]
    original_columns = list(table["columns"])
    original_values = [list(row) for row in table["values"]]
    values = [
        row + [column["values"][index] for column in relational_columns]
        for index, row in enumerate(original_values)
    ]
    columns = original_columns + [column["column_id"] for column in relational_columns]
    augmented = BinaryTable(
        table["rows"], columns, values, table["row_entities"],
        table.get("column_entities"))
    concepts = build(augmented)["concepts"]
    version = lattice_version(1, concepts)
    initial = snapshot["initial_lattices"][category]
    context_record = {
        "category": category, "rows": table["rows"], "columns": columns,
        "values": values, "row_entities": table["row_entities"],
        "original_columns": original_columns,
        "original_values": original_values,
        "relational_columns": relational_columns,
    }
    lattice_record = {
        "category": category, "round": 1, "id": version, "version": version,
        "input_lattice_id": initial["id"],
        "input_lattice_version": initial["version"],
        "concepts": concepts,
    }
    return context_record, lattice_record


def scale_round(snapshot, resolved):
    raw = _raw_attributes(snapshot, resolved)
    contexts, lattices, aliases = {}, {}, []
    categories = [category for category in CATEGORIES
                  if category in snapshot["objects"]]
    for category in categories:
        objects = snapshot["objects"][category]
        original_columns = snapshot["contexts"][category]["columns"]
        relational = _merged_columns(objects, raw[category], original_columns)
        context, lattice = _context_and_lattice(snapshot, category, relational)
        contexts[category] = context
        lattices[category] = lattice
        for column in relational:
            aliases.extend(column["aliases"])
    return {
        "contexts": contexts, "lattices": lattices,
        "aliases": aliases,
        "alias_index": {alias["alias_id"]: alias for alias in aliases},
    }
