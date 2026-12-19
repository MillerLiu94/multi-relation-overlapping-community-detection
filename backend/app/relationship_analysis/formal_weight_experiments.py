"""Build and persist version-pinned formal weight experiment results."""
from datetime import datetime, timezone

from .formal_weight_experiment_store import save_experiment
from .stage_evidence import STAGES
from .stage_source import InferenceStageSource
from .stage_weight_comparison import compare_stages
from .stage_weights import stage_response


def create_experiment(store, dataset_id, job_id, stages, people=None):
    source = InferenceStageSource(store, dataset_id, job_id)
    job = source.job
    if not stages or len(set(stages)) != len(stages) or any(stage not in STAGES for stage in stages):
        raise ValueError("請選擇一個或多個不同的推理階段。")
    ordered = [stage for stage in STAGES if stage in stages]
    if len(ordered) == 1:
        result = stage_response(source, ordered[0], people)
    else:
        result = compare_stages(source, ordered, people, include_pairs=True)
    profile = result["weight_profile"]
    return save_experiment(store, {
        "dataset_id": dataset_id,
        "job_id": job_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "config": {
            "stages": ordered,
            "people": people,
            "data_version": job["data_version"],
            "schema_id": job["schema_id"],
            "schema_version": job["schema_version"],
            "rule_version": job.get("rule_version"),
            "weight_version": profile["id"],
        },
        "result": result,
    })
