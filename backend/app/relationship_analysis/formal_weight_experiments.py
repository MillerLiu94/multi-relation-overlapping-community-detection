"""Build and persist version-pinned formal weight experiment results."""
from datetime import datetime, timezone

from ..errors import ConflictError
from ..inference import jobs
from .formal_weight_experiment_store import save_experiment
from .stage_weight_comparison import stage_weight_comparison
from .stage_weights import stage_weights
from .stage_evidence import STAGES


def create_experiment(store, dataset_id, job_id, stages, people=None):
    job = jobs.read_job(store, dataset_id, job_id)
    if not stages or len(set(stages)) != len(stages) or any(stage not in STAGES for stage in stages):
        raise ConflictError("請選擇一個或多個不同的推理階段。")
    ordered = [stage for stage in STAGES if stage in stages]
    if len(ordered) == 1:
        result = stage_weights(store, dataset_id, job_id, ordered[0], people,
                               include_all_pairs=True)
        result.pop("_all_pairs", None)
    else:
        result = stage_weight_comparison(store, dataset_id, job_id, ordered, people,
                                         include_pairs=True)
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
