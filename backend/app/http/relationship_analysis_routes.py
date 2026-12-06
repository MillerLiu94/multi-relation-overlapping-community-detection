"""Sec3 relationship analysis and weight profile API."""
from math import isfinite
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..relationship_analysis.communities import detect_communities
from ..relationship_analysis.service import analyze
from ..relationship_analysis.rca_input import prepare_binary_rca_input
from ..relationship_analysis.person_context_matrices import build_person_context_matrices
from ..relationship_analysis.weights import list_weights, save_weights
from ..relationship_analysis.distance import query_frequency_weighted_distance
from ..relationship_analysis.rca import run_rca
from . import routes

router = APIRouter(prefix="/api")


class WeightInput(BaseModel):
    weights: dict[str, Any]


class CoverageReplayInput(BaseModel):
    data_version: str
    coverage_export: dict[str, Any]
    weight_version: str | None = None
    rule_version: str | None = None
    strategy_version: str | None = None


class RcaInputRequest(BaseModel):
    analysis_export: dict[str, Any]
    selected_types: list[str]


class ContextMatricesRequest(BaseModel):
    analysis_export: dict[str, Any]


class RcaRoundRequest(BaseModel):
    selected_types: list[str] = Field(min_length=1)
    minimum_size: int = Field(default=3, ge=3, strict=True)


class CommunityRequest(BaseModel):
    selected_types: list[str] = Field(min_length=1)
    threshold: float = Field(strict=True)
    minimum_size: int = Field(ge=3, strict=True)
    data_version: str | None = None
    weight_version: str | None = None


class InteractionEvent(BaseModel):
    people: list[str]
    date: str
    primary_type: str


class SingleTypeDistanceRequest(BaseModel):
    analysis_export: dict[str, Any]
    selected_type: str | None = None
    selected_types: list[str] | None = None
    weight_version: str | None = None
    start_date: str
    end_date: str
    observation_coverage: str = "unknown"
    events: list[InteractionEvent] = Field(default_factory=list)


@router.get("/relationship-weights")
def get_weight_profiles():
    return list_weights(routes.store)


@router.post("/relationship-weights", status_code=201)
def create_weight_profile(payload: WeightInput):
    try:
        return save_weights(routes.store, payload.weights)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/datasets/{identifier}/relationship-analysis")
def get_relationship_analysis(identifier: str, data_version: str | None = None,
                              weight_version: str | None = None,
                              rule_version: str | None = None,
                              strategy_version: str | None = None):
    try:
        return analyze(routes.store, identifier, data_version, weight_version,
                       rule_version=rule_version, strategy_version=strategy_version)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到資料集、資料版本或權重版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/datasets/{identifier}/relationship-analysis/replay")
def replay_relationship_analysis(identifier: str, payload: CoverageReplayInput):
    try:
        return analyze(routes.store, identifier, payload.data_version,
                       payload.weight_version, payload.coverage_export,
                       payload.rule_version, payload.strategy_version)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到資料集、資料版本或權重版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/datasets/{identifier}/relationship-analysis/communities")
def get_communities(identifier: str, payload: CommunityRequest):
    if not isfinite(payload.threshold) or payload.threshold < 0:
        raise HTTPException(status_code=422, detail="距離門檻必須為非負有限數值。")
    try:
        analysis = analyze(routes.store, identifier, payload.data_version, payload.weight_version)
        return detect_communities(analysis, payload.selected_types, payload.threshold, payload.minimum_size)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到資料集、資料版本或權重版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/relationship-analysis/rca-input")
def prepare_rca_input(payload: RcaInputRequest):
    try:
        return prepare_binary_rca_input(payload.analysis_export, payload.selected_types)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/relationship-analysis/person-context-matrices")
def person_context_matrices(payload: ContextMatricesRequest):
    try:
        return build_person_context_matrices(payload.analysis_export)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/datasets/{identifier}/relationship-analysis/rca")
def relationship_concept_analysis(identifier: str, payload: RcaRoundRequest):
    try:
        return run_rca(routes.store, identifier, payload.selected_types, payload.minimum_size)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到指定的資料集或資料版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/relationship-analysis/single-type-distance")
def single_type_distance(payload: SingleTypeDistanceRequest):
    try:
        request = payload.model_dump()
        request["events"] = [event.model_dump() for event in payload.events]
        return query_frequency_weighted_distance(routes.store, request)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到指定的權重版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
