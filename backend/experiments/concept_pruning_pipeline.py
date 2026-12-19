"""由封存脈絡執行未剪枝概念列舉、候選篩選與候選內分群。"""
from app.formal_contexts.tables import BinaryTable
from app.relationship_analysis.candidate_experiments import _candidate_result
from app.relationship_analysis.rca_scaling import _candidate_diagnostics
from concept_enumeration import ENUMERATOR_VERSION, enumerate_concepts


def _original_table(matrix):
    columns = list(matrix["original_attributes"]["columns"])
    values = [row[:len(columns)] for row in matrix["values"]]
    people = list(matrix["people"])
    return BinaryTable(
        people, columns, values,
        [{"uri": uri, "label": uri} for uri in people])


def _clustering_input(distance):
    return {
        "status": distance.get("status", "complete"),
        "people": list(distance["people"]),
        "distance_matrix": distance["matrix"],
        "threshold": distance["threshold"],
        "minimum_size": distance["minimum_size"],
        "communities": distance["e4_communities"],
        "retained_edge_count": distance["retained_edge_count"],
        "selected_types": distance.get("selected_types"),
    }


def run_pipeline(context):
    matrix = context["matrix"]
    concepts = enumerate_concepts(matrix["people"], matrix["columns"], matrix["values"])
    diagnostics = _candidate_diagnostics(
        _original_table(matrix),
        [{"id": row["id"], "objects": row["extent"], "attributes": row["intent"]}
         for row in concepts],
        matrix["relation_attributes"], context["distance"]["minimum_size"])
    candidates = [row for row in diagnostics if row["eligible"]]
    excluded = [row for row in diagnostics if not row["eligible"]]
    clustering_result = _candidate_result(
        _clustering_input(context["distance"]), candidates,
        rca={"status": "complete"})
    return {
        "enumeration": {
            "enumerator_version": ENUMERATOR_VERSION,
            "concepts": concepts,
        },
        "candidate_selection": {
            "candidates": candidates,
            "excluded_concepts": excluded,
        },
        "clustering_result": clustering_result,
    }
