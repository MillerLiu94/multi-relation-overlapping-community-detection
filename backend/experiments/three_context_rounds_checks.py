"""多輪結果的共用欄位、概念格簽章與逐輪保存檢查。"""
from three_context_rules import short


def names_tuple(uris):
    return tuple(sorted(short(uri) for uri in uris))


def has_extent(lattice, names):
    expected = tuple(sorted(names))
    return any(names_tuple(concept["objects"]) == expected
               for concept in lattice["concepts"])


def columns_sig(record):
    return {
        category: sorted(
            tuple(sorted(column["objects"]))
            for column in context["relational_columns"])
        for category, context in record["contexts"].items()
    }


def lattices_sig(record):
    return {
        category: sorted(
            (names_tuple(concept["objects"]),
             tuple(sorted(concept["attributes"])))
            for concept in lattice["concepts"])
        for category, lattice in record["lattices"].items()
    }


def alias_pairs(alias):
    return {
        names_tuple([obj])[0]: sorted(
            tuple(names_tuple(pair)) for pair in pairs)
        for obj, pairs in alias["supporting_pairs_by_object"].items()
    }


def all_round_checks(cases):
    checks = {}
    for key, case in cases.items():
        result = case["result"]
        if "rounds" not in result:
            continue
        valid = bool(result["rounds"])
        previous_versions = {
            category: lattice["version"]
            for category, lattice in result["initial_lattices"].items()}
        for record in result["rounds"]:
            if record["input_lattice_versions"] != previous_versions:
                valid = False
            if set(record["lattice_versions"]) != set(result["objects"]):
                valid = False
            if set(record.get("new_columns", {})) != set(result["objects"]):
                valid = False
            for category, columns in record.get("new_columns", {}).items():
                if [column["column_id"] for column in columns] != record.get(
                        "new_column_ids", {}).get(category):
                    valid = False
            for category, context in record["contexts"].items():
                original = set(context["original_columns"])
                relational_ids = [column["column_id"]
                                  for column in context["relational_columns"]]
                if original & set(relational_ids):
                    valid = False
                if len(relational_ids) != len(set(relational_ids)):
                    valid = False
                if context["category"] != category:
                    valid = False
            for alias in record["aliases"]:
                if alias["target_concept"]["id"] is None:
                    valid = False
                if not alias["input_lattice_version"] or not alias["readings"]:
                    valid = False
                if set(alias["supporting_pairs_by_object"]) != set(alias["objects"]):
                    valid = False
                if not all(alias["supporting_pairs_by_object"].values()):
                    valid = False
            previous_versions = record["lattice_versions"]
        checks[f"{key}_rounds_save_versions_columns_aliases_support"] = valid
    return checks
