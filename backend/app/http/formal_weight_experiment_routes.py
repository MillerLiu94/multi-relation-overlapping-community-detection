"""Save, browse, and download formal inference-stage weight experiments."""
import json
from typing import Literal

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from ..ontology import inference_jobs
from ..relationship_analysis.formal_weight_experiment_store import (
    list_experiments, load_experiment,
)
from ..relationship_analysis.formal_weight_experiments import create_experiment
from . import routes

router = APIRouter(prefix="/api/datasets/{dataset_id}/inference-jobs/{job_id}/formal-weight-experiments")


class ExperimentInput(BaseModel):
    stages: list[Literal["S0", "S1", "S2"]] = Field(min_length=1, max_length=3)
    people: list[str] | None = Field(default=None, min_length=2, max_length=2)


@router.post("", status_code=201)
def save(dataset_id: str, job_id: str, payload: ExperimentInput):
    try:
        return create_experiment(routes.store, dataset_id, job_id, payload.stages, payload.people)
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的資料集或推論工作。") from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@router.get("")
def list_saved(dataset_id: str, job_id: str):
    try:
        inference_jobs.read_job(routes.store, dataset_id, job_id)
        return list_experiments(routes.store, dataset_id, job_id)
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的推論工作。") from error


@router.get("/{experiment_id}")
def read_saved(dataset_id: str, job_id: str, experiment_id: str):
    try:
        return load_experiment(routes.store, dataset_id, job_id, experiment_id)
    except FileNotFoundError as error:
        raise HTTPException(404, "找不到指定的正式權重實驗。") from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@router.get("/{experiment_id}/download")
def download(dataset_id: str, job_id: str, experiment_id: str):
    record = read_saved(dataset_id, job_id, experiment_id)
    body = json.dumps(record, ensure_ascii=False, indent=2)
    return Response(body, media_type="application/json; charset=utf-8",
                    headers={"Content-Disposition":
                             f'attachment; filename="formal-weight-experiment-{experiment_id}.json"'})
