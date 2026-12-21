"""Save, browse, and download formal inference-stage weight experiments."""
import json
from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel, Field

from ..inference import jobs
from ..relationship_analysis.formal_weight_experiment_store import (
    list_experiments, load_experiment,
)
from ..relationship_analysis.formal_weight_experiments import create_experiment
from .dependencies import StoreDep

router = APIRouter(prefix="/api/datasets/{dataset_id}/inference-jobs/{job_id}/formal-weight-experiments")


class ExperimentInput(BaseModel):
    stages: list[Literal["S0", "S1", "S2"]] = Field(min_length=1, max_length=3)
    people: list[str] | None = Field(default=None, min_length=2, max_length=2)


@router.post("", status_code=201)
def save(dataset_id: str, job_id: str, payload: ExperimentInput, store: StoreDep):
    return create_experiment(store, dataset_id, job_id, payload.stages, payload.people)


@router.get("")
def list_saved(dataset_id: str, job_id: str, store: StoreDep):
    jobs.read_job(store, dataset_id, job_id)
    return list_experiments(store, dataset_id, job_id)


@router.get("/{experiment_id}")
def read_saved(dataset_id: str, job_id: str, experiment_id: str, store: StoreDep):
    return load_experiment(store, dataset_id, job_id, experiment_id)


@router.get("/{experiment_id}/download")
def download(dataset_id: str, job_id: str, experiment_id: str, store: StoreDep):
    record = read_saved(dataset_id, job_id, experiment_id, store)
    body = json.dumps(record, ensure_ascii=False, indent=2)
    return Response(body, media_type="application/json; charset=utf-8",
                    headers={"Content-Disposition":
                             f'attachment; filename="formal-weight-experiment-{experiment_id}.json"'})
