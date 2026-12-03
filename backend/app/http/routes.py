"""HTTP API for generation, dataset browsing, tables, and graph exploration."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..datasets.store import DatasetStore
from ..datasets.metadata import display_metadata
from ..formal_contexts.tables import convert_dataset
from ..generation.config import (ConfigurationError, GenerationConfig,
                                 config_from_mapping)
from .projections import dataset_entities, dataset_graph


class RangeInput(BaseModel):
    minimum: int = Field(ge=0)
    maximum: int = Field(ge=0)


class DegreeInput(BaseModel):
    source: RangeInput
    target: RangeInput


class ConfigInput(BaseModel):
    students: int = Field(default=10, ge=0)
    teachers: int = Field(default=3, ge=0)
    overlapping_people: int = Field(default=1, ge=0)
    courses: int = Field(default=5, ge=0)
    communities: int = Field(default=3, ge=0)
    seed: int = Field(default=42, ge=0)
    friends: RangeInput | None = None
    blood: RangeInput | None = None
    attributes: dict[str, RangeInput] | None = None
    relations: dict[str, DegreeInput] | None = None


router = APIRouter(prefix="/api")
store = DatasetStore()


def _config(raw: ConfigInput) -> GenerationConfig:
    return config_from_mapping(raw.model_dump())


@router.get("/datasets")
def list_datasets():
    return store.list()


@router.delete("/datasets/{identifier}")
def delete_dataset(identifier: str):
    from ..lattices.registry import queue_for
    try:
        queue_for(store).cancel_dataset(identifier)
        store.delete(identifier)
        return {"id": identifier}
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到這份資料集。") from error


@router.post("/datasets", status_code=201)
def create_dataset(payload: ConfigInput):
    try:
        return store.create(_config(payload))
    except ValueError as error:
        reason = str(error)
        if not isinstance(error, ConfigurationError):
            reason = f"生成程序未完成，尚未證明設定不可能：{reason}"
        raise HTTPException(status_code=422, detail=reason) from error


def _load(identifier: str):
    try:
        return store.load(identifier)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到這份資料集。") from error


@router.get("/datasets/{identifier}")
def get_dataset(identifier: str):
    graph, metadata = _load(identifier)
    return {**display_metadata(metadata), "entities": dataset_entities(graph)}


@router.get("/datasets/{identifier}/tables")
def get_tables(identifier: str):
    graph, _ = _load(identifier)
    return {name: table.to_dict() for name, table in convert_dataset(graph).items()}


@router.get("/datasets/{identifier}/graph")
def get_graph(identifier: str):
    graph, metadata = _load(identifier)
    return dataset_graph(graph, metadata)



@router.post("/datasets/{identifier}/validations", status_code=201)
def validate_dataset(identifier: str):
    from ..validation.history import run
    try:
        return run(store, identifier)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到這份資料集。") from error


@router.get("/datasets/{identifier}/validations")
def validation_history(identifier: str):
    from ..validation.history import history
    try:
        return history(store, identifier)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到這份資料集。") from error

@router.post("/datasets/{identifier}/jobs", status_code=202)
def create_job(identifier: str):
    from ..lattices.registry import queue_for
    try:
        return queue_for(store).submit(identifier)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到這份資料集。") from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.get("/datasets/{identifier}/jobs")
def list_jobs(identifier: str):
    from ..lattices.registry import queue_for
    try:
        return queue_for(store).list(identifier)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到這份資料集。") from error


@router.post("/datasets/{identifier}/jobs/{job_id}/cancel")
def cancel_job(identifier: str, job_id: str):
    from ..lattices.registry import queue_for
    try:
        return queue_for(store).cancel(identifier, job_id)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到這項工作。") from error


@router.get("/datasets/{identifier}/lattices")
def latest_lattices(identifier: str):
    from ..lattices.service import latest
    try:
        return latest(store, identifier)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到這份資料集。") from error

@router.get("/schema")
def get_schema():
    from pathlib import Path
    from fastapi.responses import Response
    path = Path(__file__).resolve().parents[1] / "ontology" / "schema.ttl"
    return Response(path.read_text(encoding="utf-8-sig"), media_type="text/turtle")


@router.get("/person-relationship-rules")
def get_person_relationship_rules():
    from ..ontology.rule_history import available_rule_versions
    return available_rule_versions()


@router.get("/person-relationship-rules/{rule_version}/schema")
def get_person_relationship_schema(rule_version: str):
    from ..ontology.rule_history import schema_for
    try:
        return {"rule_version": rule_version, "turtle": schema_for(rule_version)}
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/datasets/{identifier}/person-relationships")
def get_person_relationships(identifier: str, rule_version: str | None = None,
                            data_version: str | None = None):
    from ..ontology.relationship_history import person_relationship_history
    try:
        return person_relationship_history(store, identifier, rule_version, data_version)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到指定的資料集或資料版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
