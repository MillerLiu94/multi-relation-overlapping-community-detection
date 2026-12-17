"""HTTP endpoints for saved E1–E5 threshold experiments."""
from math import isfinite

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..relationship_analysis.experiment_store import load_run
from ..relationship_analysis.evaluation import evaluate_run
from ..relationship_analysis.experiments import create_experiment, replay_experiment
from ..relationship_analysis.candidate_experiments import (
    create_candidate_experiment, replay_candidate_experiment,
)
from . import routes

router = APIRouter(prefix="/api/datasets/{identifier}/relationship-analysis/experiments")


class ExperimentRequest(BaseModel):
    thresholds: list[float] = Field(min_length=1)
    minimum_size: int = Field(default=3, ge=3, strict=True)
    mode: str = "E3"
    selected_types: list[str] | None = None
    data_version: str | None = None
    weight_version: str | None = None
    events: list[dict] = Field(default_factory=list)
    start_date: str | None = None
    end_date: str | None = None
    observation_coverage: str | None = None
    interaction_data_version: str | None = None
    analysis_export: dict | None = None
    handoff: dict | None = None
    rca_input: dict | None = None
    rca_handoff: dict | None = None
    inference_job_id: str | None = None
    source_stage: str | None = None
    job_id: str | None = None
    stage: str | None = None


class EvaluationRequest(BaseModel):
    expected_communities: list[list[str]]


@router.post("", status_code=201)
def create(identifier: str, payload: ExperimentRequest):
    values = payload.thresholds
    if any(not isfinite(value) or value < 0 for value in values):
        raise HTTPException(status_code=422, detail="距離門檻必須為非負有限數值。")
    if any(left >= right for left, right in zip(values, values[1:])):
        raise HTTPException(status_code=422, detail="門檻必須由嚴到鬆嚴格遞增。")
    provided = [value for value in (
        payload.handoff, payload.rca_handoff, payload.rca_input,
        payload.analysis_export) if value is not None]
    if len(provided) > 1:
        raise HTTPException(status_code=422, detail="請只提供一種 RCA 交接輸入。")
    handoff = provided[0] if provided else None
    if (payload.inference_job_id is not None and payload.job_id is not None
            and payload.inference_job_id != payload.job_id):
        raise HTTPException(status_code=422, detail="推理工作識別碼不一致。")
    if (payload.source_stage is not None and payload.stage is not None
            and payload.source_stage != payload.stage):
        raise HTTPException(status_code=422, detail="推理來源階段不一致。")
    job_id = payload.inference_job_id if payload.inference_job_id is not None else payload.job_id
    stage = payload.source_stage if payload.source_stage is not None else payload.stage
    if (job_id or stage) and handoff is not None:
        raise HTTPException(status_code=422, detail="推理來源與 RCA 交接輸入只能擇一提供。")
    try:
        if payload.mode == "E5":
            return create_candidate_experiment(
                routes.store, identifier, payload.data_version, payload.weight_version,
                values, payload.minimum_size, payload.events, payload.start_date,
                payload.end_date, payload.observation_coverage, payload.selected_types,
                payload.interaction_data_version, handoff_export=handoff,
                inference_job_id=job_id, source_stage=stage)
        if handoff is not None:
            raise ValueError("RCA 交接只適用於 E5 執行。")
        return create_experiment(routes.store, identifier, payload.data_version,
                                 payload.weight_version, values, payload.minimum_size,
                                 payload.mode, payload.selected_types, payload.events,
                                 payload.start_date, payload.end_date,
                                 payload.observation_coverage,
                                 payload.interaction_data_version,
                                 inference_job_id=job_id, source_stage=stage)
    except FileNotFoundError as error:
        if str(error).startswith("interaction-v1-"):
            raise HTTPException(status_code=404,
                                detail="找不到指定的互動事件資料版本。") from error
        raise HTTPException(status_code=404, detail="找不到資料集、資料版本或權重版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/{run_id}")
def get(identifier: str, run_id: str):
    try:
        return load_run(routes.store, identifier, run_id)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到指定的實驗紀錄。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/{run_id}/replay", status_code=201)
def replay(identifier: str, run_id: str):
    try:
        record = load_run(routes.store, identifier, run_id)
        if record.get("config", {}).get("mode") == "E5":
            return replay_candidate_experiment(routes.store, identifier, run_id)
        return replay_experiment(routes.store, identifier, run_id)
    except FileNotFoundError as error:
        if str(error).startswith("interaction-v1-"):
            raise HTTPException(status_code=404,
                                detail="保存的互動事件資料版本已不存在，無法重跑。") from error
        raise HTTPException(status_code=404, detail="找不到實驗紀錄或其輸入版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/{run_id}/evaluation")
def evaluate(identifier: str, run_id: str, payload: EvaluationRequest):
    try:
        record = load_run(routes.store, identifier, run_id)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到指定的實驗紀錄。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if not record.get("results"):
        raise HTTPException(status_code=422, detail="實驗紀錄沒有可評估的分群結果。")
    first = (record.get("e4_results", [])[0]
             if record.get("config", {}).get("mode") == "E5" else record["results"][0])
    people = set(first.get("people", []))
    if any(not group or len(group) != len(set(group)) for group in payload.expected_communities):
        raise HTTPException(status_code=422, detail="預期社群不得為空，且同一社群內人物不可重複。")
    if any(person not in people for group in payload.expected_communities for person in group):
        raise HTTPException(status_code=422, detail="預期社群包含 RDF 快照中不存在的人物 URI。")
    return {"run_id": run_id, "expected_communities": payload.expected_communities,
            "results": evaluate_run(record, payload.expected_communities)}
