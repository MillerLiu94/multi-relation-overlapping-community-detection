"""Raw RDF snapshot handoff API for downstream reasoning modules."""
from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..datasets import handoffs
from .dependencies import StoreDep

router = APIRouter(prefix="/api/datasets")


class HandoffInput(BaseModel):
    data_version: str = Field(min_length=1)
    schema_version: str = Field(min_length=1)


@router.post("/{dataset_id}/handoffs", status_code=201)
def create_handoff(dataset_id: str, payload: HandoffInput, store: StoreDep):
    return handoffs.create(store, dataset_id, payload.data_version, payload.schema_version)


@router.get("/{dataset_id}/handoffs")
def list_handoffs(dataset_id: str, store: StoreDep):
    return handoffs.list_for_dataset(store, dataset_id)


@router.get("/{dataset_id}/handoffs/{handoff_id}")
def get_handoff(dataset_id: str, handoff_id: str, store: StoreDep):
    return handoffs.load(store, dataset_id, handoff_id)
