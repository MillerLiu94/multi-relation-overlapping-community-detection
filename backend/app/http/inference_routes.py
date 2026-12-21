"""Submit and reopen version-pinned RDFS inference jobs."""
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel

from ..inference import jobs, standard
from ..relationship_analysis.stage_weight_comparison import stage_weight_comparison
from ..relationship_analysis.stage_weights import stage_weights
from .dependencies import StoreDep

router = APIRouter(prefix="/api")
jobs_path = "/datasets/{dataset_id}/inference-jobs"


class InferenceJobInput(BaseModel):
    data_version: str
    schema_id: str
    schema_version: str
    mode: Literal["standard-rdfs", "rdfs-with-custom-rules"] = "standard-rdfs"


@router.get("/inference-schemas")
def list_schemas():
    return [metadata for metadata, _ in standard.schemas()]


@router.post(jobs_path, status_code=202)
def submit_job(dataset_id: str, payload: InferenceJobInput, store: StoreDep):
    return jobs.submit(store, dataset_id, **payload.model_dump())


@router.get(jobs_path)
def list_jobs(dataset_id: str, store: StoreDep):
    return jobs.list_jobs(store, dataset_id)


@router.get(jobs_path + "/{job_id}")
def read_job(dataset_id: str, job_id: str, store: StoreDep):
    return jobs.read_job(store, dataset_id, job_id)


@router.post(jobs_path + "/{job_id}/replay", status_code=202)
def replay_job(dataset_id: str, job_id: str, store: StoreDep):
    return jobs.replay(store, dataset_id, job_id)


@router.post(jobs_path + "/{job_id}/cancel")
def cancel_job(dataset_id: str, job_id: str, store: StoreDep):
    return jobs.cancel(store, dataset_id, job_id)


@router.get(jobs_path + "/{job_id}/result")
def read_result(dataset_id: str, job_id: str, store: StoreDep):
    return jobs.read_result(store, dataset_id, job_id)


@router.get(jobs_path + "/{job_id}/stage-weights/{stage}")
def read_stage_weights(dataset_id: str, job_id: str, stage: Literal["S0", "S1", "S2"],
                       store: StoreDep,
                       person: Annotated[list[str] | None, Query()] = None):
    return stage_weights(store, dataset_id, job_id, stage, person)


@router.get(jobs_path + "/{job_id}/stage-weight-comparison")
def read_stage_weight_comparison(dataset_id: str, job_id: str,
                                 stage: Annotated[list[str], Query()],
                                 store: StoreDep,
                                 person: Annotated[list[str] | None, Query()] = None):
    return stage_weight_comparison(store, dataset_id, job_id, stage, person)
