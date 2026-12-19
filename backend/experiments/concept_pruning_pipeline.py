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


def stage_inputs(context):
    """預先載入分階段共用的表格與距離輸入，供計時區間外準備。"""
    return {
        "original_table": _original_table(context["matrix"]),
        "clustering_input": _clustering_input(context["distance"]),
    }


def enumerate_stage(context, pruning):
    matrix = context["matrix"]
    threshold = context["distance"]["minimum_size"]
    return run_enumeration(
        matrix["people"], matrix["columns"], matrix["values"],
        minimum_support=threshold if pruning else None)


def candidate_stage(context, prepared, enumeration):
    matrix = context["matrix"]
    threshold = context["distance"]["minimum_size"]
    diagnostics = _candidate_diagnostics(
        prepared["original_table"],
        [{"id": row["id"], "objects": row["extent"], "attributes": row["intent"]}
         for row in enumeration["concepts"]],
        matrix["relation_attributes"], threshold)
    return {
        "candidates": [row for row in diagnostics if row["eligible"]],
        "excluded_concepts": [row for row in diagnostics if not row["eligible"]],
    }


def clustering_stage(prepared, candidate_selection):
    return _candidate_result(
        prepared["clustering_input"], candidate_selection["candidates"],
        rca={"status": "complete"})


def assemble_pipeline(context, pruning, enumeration, candidate_selection,
                      clustering_result):
    return {
        "settings": group_settings(context, pruning),
        "enumeration": enumeration,
        "candidate_selection": candidate_selection,
        "clustering_result": clustering_result,
    }


def run_pipeline(context, *, pruning=False):
    prepared = stage_inputs(context)
    enumeration = enumerate_stage(context, pruning)
    candidate_selection = candidate_stage(context, prepared, enumeration)
    clustering_result = clustering_stage(prepared, candidate_selection)
    return assemble_pipeline(
        context, pruning, enumeration, candidate_selection, clustering_result)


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
