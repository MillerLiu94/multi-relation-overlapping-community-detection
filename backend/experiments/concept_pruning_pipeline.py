"""由封存脈絡執行同一列舉器的未剪枝與剪枝流程，以及候選與分群。"""
from app.formal_contexts.tables import BinaryTable
from app.relationship_analysis.candidate_experiments import _candidate_result
from app.relationship_analysis.rca_scaling import _candidate_diagnostics
from concept_enumeration import ENUMERATOR_VERSION, PRUNING_POSITION, run_enumeration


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


def _group_settings(context, pruning):
    distance = context["distance"]
    settings = context["settings"]
    threshold = distance["minimum_size"]
    pruning_settings = (
        {
            "enabled": True,
            "position": PRUNING_POSITION,
            "threshold": threshold,
            "threshold_source": "minimum_size",
        }
        if pruning
        else {"enabled": False, "position": "none"}
    )
    return {
        **settings,
        "support_threshold": threshold if pruning else settings.get(
            "support_threshold", threshold),
        "pruning": pruning_settings,
        "minimum_size": distance["minimum_size"],
        "distance_threshold": distance["threshold"],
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
        "settings": _group_settings(context, pruning),
        "enumeration": enumeration,
        "candidate_selection": {
            "candidates": candidates,
            "excluded_concepts": excluded,
        },
        "clustering_result": clustering_result,
    }


def _annotate_pruning_records(records, unpruned_concepts):
    lookup = {
        (tuple(sorted(row["extent"])), tuple(sorted(row["intent"]))): row["id"]
        for row in unpruned_concepts
    }
    for record in records:
        key = (
            tuple(sorted(record["extent"])),
            tuple(sorted(record["intent"])),
        )
        record["unpruned_concept_id"] = lookup.get(key)


def run_groups(context):
    unpruned = run_pipeline(context)
    pruned = run_pipeline(context, pruning=True)
    _annotate_pruning_records(
        pruned["enumeration"]["pruning_records"],
        unpruned["enumeration"]["concepts"])
    return {"unpruned": unpruned, "pruned": pruned}
