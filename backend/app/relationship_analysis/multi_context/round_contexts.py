"""單輪形式脈絡、概念格重算與固定點比較用的簽章。"""
from ...formal_contexts.tables import BinaryTable
from ...lattices.service import build
from .versions import lattice_version


def build_round_context(snapshot, category, relational_columns):
    table = snapshot["contexts"][category]
    original_columns = list(table["columns"])
    original_values = [list(row) for row in table["values"]]
    values = [
        row + [column["values"][index] for column in relational_columns]
        for index, row in enumerate(original_values)
    ]
    columns = original_columns + [column["column_id"] for column in relational_columns]
    return {
        "category": category, "rows": table["rows"], "columns": columns,
        "values": values, "row_entities": table["row_entities"],
        "original_columns": original_columns,
        "original_values": original_values,
        "relational_columns": relational_columns,
    }


def build_round_lattice(snapshot, category, context, input_lattice, round_number):
    original = snapshot["contexts"][category]
    augmented = BinaryTable(
        context["rows"], context["columns"], context["values"],
        context["row_entities"], original.get("column_entities"))
    concepts = build(augmented)["concepts"]
    version = lattice_version(round_number, concepts)
    return {
        "category": category, "round": round_number,
        "id": version, "version": version,
        "input_lattice_id": input_lattice["id"],
        "input_lattice_version": input_lattice["version"],
        "concepts": concepts,
    }


def lattice_signature(lattice):
    concepts = lattice["concepts"] if isinstance(lattice, dict) else lattice
    return sorted(
        (tuple(sorted(concept["objects"])), tuple(sorted(concept["attributes"])))
        for concept in concepts)


def columns_signature(contexts, categories):
    return {
        category: sorted(
            tuple(sorted(column["objects"]))
            for column in contexts[category]["relational_columns"])
        for category in categories
    }
