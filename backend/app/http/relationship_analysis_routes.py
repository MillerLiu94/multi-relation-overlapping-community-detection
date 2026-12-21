"""Sec3 relationship analysis and weight profile API."""
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..relationship_analysis.distance import query_frequency_weighted_distance
from ..relationship_analysis.person_context_matrices import build_person_context_matrices
from ..relationship_analysis.rca_input import prepare_binary_rca_input
from ..relationship_analysis.service import analyze
from ..relationship_analysis.weights import list_weights, save_weights
from .dependencies import StoreDep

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
def get_weight_profiles(store: StoreDep):
    return list_weights(store)


@router.post("/relationship-weights", status_code=201)
def create_weight_profile(payload: WeightInput, store: StoreDep):
    return save_weights(store, payload.weights)


@router.get("/datasets/{identifier}/relationship-analysis")
def get_relationship_analysis(identifier: str, store: StoreDep, data_version: str | None = None,
                              weight_version: str | None = None,
                              rule_version: str | None = None,
                              strategy_version: str | None = None):
    return analyze(store, identifier, data_version, weight_version,
                   rule_version=rule_version, strategy_version=strategy_version)


@router.post("/datasets/{identifier}/relationship-analysis/replay")
def replay_relationship_analysis(identifier: str, payload: CoverageReplayInput, store: StoreDep):
    return analyze(store, identifier, payload.data_version,
                   payload.weight_version, payload.coverage_export,
                   payload.rule_version, payload.strategy_version)


@router.post("/relationship-analysis/rca-input")
def prepare_rca_input(payload: RcaInputRequest):
    return prepare_binary_rca_input(payload.analysis_export, payload.selected_types)


@router.post("/relationship-analysis/person-context-matrices")
def person_context_matrices(payload: ContextMatricesRequest):
    return build_person_context_matrices(payload.analysis_export)


@router.post("/relationship-analysis/single-type-distance")
def single_type_distance(payload: SingleTypeDistanceRequest, store: StoreDep):
    request = payload.model_dump()
    request["events"] = [event.model_dump() for event in payload.events]
    return query_frequency_weighted_distance(store, request)
