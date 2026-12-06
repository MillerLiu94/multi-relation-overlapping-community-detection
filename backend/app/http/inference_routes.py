"""Submit and reopen version-pinned RDFS inference jobs."""
from fastapi import APIRouter, HTTPException, Query
from typing import Annotated, Literal

from pydantic import BaseModel

from ..ontology import inference_jobs, standard_rdfs
from ..relationship_analysis.stage_community_comparison import stage_community_comparison
from ..relationship_analysis.stage_weight_comparison import stage_weight_comparison
from ..relationship_analysis.stage_weights import stage_weights
from . import routes

router = APIRouter(prefix="/api")
jobs_path = "/datasets/{dataset_id}/inference-jobs"


class InferenceJobInput(BaseModel):
    data_version: str
    schema_id: str
    schema_version: str
    mode: Literal["standard-rdfs", "rdfs-with-custom-rules"] = "standard-rdfs"


@router.get("/inference-schemas")
def list_schemas():
    return [metadata for metadata, _ in standard_rdfs.schemas()]


@router.post(jobs_path, status_code=202)
def submit_job(dataset_id: str, payload: InferenceJobInput):
    try:
        return inference_jobs.submit(routes.store, dataset_id, **payload.model_dump())
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的資料集快照或 Schema 版本。") from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@router.get(jobs_path)
def list_jobs(dataset_id: str):
    try:
        return inference_jobs.list_jobs(routes.store, dataset_id)
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的資料集。") from error


@router.get(jobs_path + "/{job_id}")
def read_job(dataset_id: str, job_id: str):
    try:
        return inference_jobs.read_job(routes.store, dataset_id, job_id)
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的推論工作。") from error


@router.post(jobs_path + "/{job_id}/replay", status_code=202)
def replay_job(dataset_id: str, job_id: str):
    try:
        return inference_jobs.replay(routes.store, dataset_id, job_id)
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的推論工作。") from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@router.post(jobs_path + "/{job_id}/cancel")
def cancel_job(dataset_id: str, job_id: str):
    try:
        return inference_jobs.cancel(routes.store, dataset_id, job_id)
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的推論工作。") from error


@router.get(jobs_path + "/{job_id}/result")
def read_result(dataset_id: str, job_id: str):
    try:
        return inference_jobs.read_result(routes.store, dataset_id, job_id)
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的推論結果。") from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@router.get(jobs_path + "/{job_id}/stage-weights/{stage}")
def read_stage_weights(dataset_id: str, job_id: str, stage: Literal["S0", "S1", "S2"],
                       person: Annotated[list[str] | None, Query()] = None):
    try:
        return stage_weights(routes.store, dataset_id, job_id, stage, person)
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的推論結果。") from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@router.get(jobs_path + "/{job_id}/stage-weight-comparison")
def read_stage_weight_comparison(dataset_id: str, job_id: str,
                                 stage: Annotated[list[str], Query()],
                                 person: Annotated[list[str] | None, Query()] = None):
    try:
        return stage_weight_comparison(routes.store, dataset_id, job_id, stage, person)
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的推論結果。") from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@router.get(jobs_path + "/{job_id}/stage-community-comparison")
def read_stage_community_comparison(
        dataset_id: str, job_id: str,
        stage: Annotated[list[str] | None, Query()] = None):
    try:
        return stage_community_comparison(routes.store, dataset_id, job_id, stage)
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的推論結果。") from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
