"""HTTP API for dataset generation, browsing, tables, and graph views."""
from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..datasets.metadata import display_metadata
from ..formal_contexts.tables import convert_dataset
from ..generation.config import GenerationConfig, config_from_mapping
from .dependencies import StoreDep
from .projections import dataset_entities, dataset_graph

router = APIRouter(prefix="/api")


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


def _config(raw: ConfigInput) -> GenerationConfig:
    return config_from_mapping(raw.model_dump())


@router.get("/datasets")
def list_datasets(store: StoreDep):
    return store.list()


@router.post("/datasets", status_code=201)
def create_dataset(payload: ConfigInput, store: StoreDep):
    return store.create(_config(payload))


@router.get("/datasets/{identifier}")
def get_dataset(identifier: str, store: StoreDep):
    graph, metadata = store.load(identifier)
    return {**display_metadata(metadata), "entities": dataset_entities(graph)}


@router.get("/datasets/{identifier}/tables")
def get_tables(identifier: str, store: StoreDep):
    graph, _ = store.load(identifier)
    return {name: table.to_dict() for name, table in convert_dataset(graph).items()}


@router.get("/datasets/{identifier}/graph")
def get_graph(identifier: str, store: StoreDep):
    graph, metadata = store.load(identifier)
    return dataset_graph(graph, metadata)
