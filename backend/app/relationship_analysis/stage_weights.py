"""Serialize one inference stage projection for the HTTP contract."""
from .catalog import RELATION_TYPES
from .stage_source import InferenceStageSource
from .weights import EXAMPLE


def _requested_pair(person_ids, known_people):
    if (len(set(person_ids)) != 2 or len(person_ids) != 2
            or not all(uri in known_people for uri in person_ids)):
        raise ValueError("請指定此推論工作中的兩個不同人物 URI。")
    return tuple(sorted(person_ids))


def _zero_pair(pair):
    return {
        "people": list(pair),
        "relationships": {
            kind: {
                "fact_status": "not_acquired", "counted": False, "weight": 0,
                "facts": [], "shared_entities": [], "supporting_facts": [],
            }
            for kind in RELATION_TYPES
        },
        "total_weight": 0,
    }


def stage_response(source, stage, person_ids=None):
    view = source.stage(stage)
    rows = view.weight_rows
    if person_ids is not None:
        pair = _requested_pair(person_ids, source.person_ids)
        pairs = [row for row in rows if row["people"] == list(pair)]
        if not pairs:
            pairs = [_zero_pair(pair)]
    else:
        pairs = rows
    return {
        "dataset_id": source.dataset_id, "job_id": source.job_id,
        "data_version": source.job["data_version"],
        "schema_id": source.job.get("schema_id"),
        "schema_version": source.job.get("schema_version"),
        "rule_version": source.job.get("rule_version"),
        "stage": stage, "available_stages": source.available_stages,
        "people": source.people,
        "relation_types": {kind: {"label": label, "property": str(predicate)}
                           for kind, (label, predicate) in RELATION_TYPES.items()},
        "weight_profile": source.weight_profile,
        "coverage": source.coverage,
        "coverage_complete": all(status == "complete" for status in source.coverage.values()),
        "issues": view.issues,
        "pairs": pairs,
    }


def stage_weights(store, dataset_id, job_id, stage, person_ids=None):
    source = InferenceStageSource(store, dataset_id, job_id, weight_profile=EXAMPLE)
    return stage_response(source, stage, person_ids)
