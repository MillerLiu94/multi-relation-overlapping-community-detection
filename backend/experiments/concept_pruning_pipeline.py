"""由封存脈絡執行同一列舉器的未剪枝與剪枝流程，以及候選與分群。"""
from app.formal_contexts.tables import BinaryTable
from app.relationship_analysis.candidate_experiments import _candidate_result
from app.relationship_analysis.rca_scaling import _candidate_diagnostics
from concept_enumeration import run_enumeration
from concept_pruning_groups import paired_groups
from concept_pruning_identities import concept_key
from concept_pruning_settings import group_settings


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


def run_pipeline(context, *, pruning=False):
    matrix = context["matrix"]
    threshold = context["distance"]["minimum_size"]
    enumeration = run_enumeration(
        matrix["people"], matrix["columns"], matrix["values"],
        minimum_support=threshold if pruning else None)
    concepts = enumeration["concepts"]
    diagnostics = _candidate_diagnostics(
        _original_table(matrix),
        [{"id": row["id"], "objects": row["extent"], "attributes": row["intent"]}
         for row in concepts],
        matrix["relation_attributes"], threshold)
    candidates = [row for row in diagnostics if row["eligible"]]
    excluded = [row for row in diagnostics if not row["eligible"]]
    clustering_result = _candidate_result(
        _clustering_input(context["distance"]), candidates,
        rca={"status": "complete"})
    return {
        "settings": group_settings(context, pruning),
        "enumeration": enumeration,
        "candidate_selection": {
            "candidates": candidates,
            "excluded_concepts": excluded,
        },
        "clustering_result": clustering_result,
    }


def _annotate_pruning_records(records, unpruned_concepts):
    lookup = {concept_key(row): row["id"] for row in unpruned_concepts}
    for record in records:
        record["unpruned_concept_id"] = lookup.get(concept_key(record))


def run_groups(context):
    unpruned = run_pipeline(context)
    pruned = run_pipeline(context, pruning=True)
    _annotate_pruning_records(
        pruned["enumeration"]["pruning_records"],
        unpruned["enumeration"]["concepts"])
    return paired_groups(unpruned, pruned)
