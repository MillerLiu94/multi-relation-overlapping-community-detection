"""HTTP APIs for publishing and querying interaction-data versions."""
from typing import Any

from fastapi import APIRouter, HTTPException

from ..interaction_data.service import publish, version, versions
from ..relationship_analysis.versioned_distance import query_versioned_distance
from . import routes

router = APIRouter(prefix="/api")


@router.post("/datasets/{identifier}/interaction-data-versions", status_code=201)
def publish_interaction_data(identifier: str, payload: dict[str, Any]):
    try:
        return publish(routes.store, identifier, payload)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到資料集或指定的 RDF 快照版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/datasets/{identifier}/interaction-data-versions")
def list_interaction_data(identifier: str):
    try:
        return versions(routes.store, identifier)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到這份資料集。") from error


@router.get("/datasets/{identifier}/interaction-data-versions/{version_id}")
def get_interaction_data(identifier: str, version_id: str):
    try:
        return version(routes.store, identifier, version_id)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到指定的互動事件資料版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/datasets/{identifier}/relationship-analysis/versioned-distance")
def versioned_distance(identifier: str, payload: dict[str, Any]):
    try:
        return query_versioned_distance(routes.store, identifier, payload)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="找不到資料集或指定的互動事件／權重版本。") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
