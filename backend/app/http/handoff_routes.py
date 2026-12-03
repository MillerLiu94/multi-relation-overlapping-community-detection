"""Raw RDF snapshot handoff API for downstream reasoning modules."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..datasets import handoffs
from . import routes

router = APIRouter(prefix="/api/datasets")


class HandoffInput(BaseModel):
    data_version: str = Field(min_length=1)
    schema_version: str = Field(min_length=1)


@router.post("/{dataset_id}/handoffs", status_code=201)
def create_handoff(dataset_id: str, payload: HandoffInput):
    try:
        return handoffs.create(routes.store, dataset_id, payload.data_version,
                               payload.schema_version)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404,
                            detail="找不到指定的原始 RDF 快照，未使用目前版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/{dataset_id}/handoffs")
def list_handoffs(dataset_id: str):
    try:
        return handoffs.list_for_dataset(routes.store, dataset_id)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到這份資料集。") from error


@router.get("/{dataset_id}/handoffs/{handoff_id}")
def get_handoff(dataset_id: str, handoff_id: str):
    try:
        return handoffs.load(routes.store, dataset_id, handoff_id)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到指定的交接或原始 RDF 快照。") from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
