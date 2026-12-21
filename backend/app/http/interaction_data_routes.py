"""HTTP APIs for publishing and querying interaction-data versions."""
from typing import Any

from fastapi import APIRouter

from ..interaction_data.service import publish, version, versions
from ..relationship_analysis.versioned_distance import query_versioned_distance
from .dependencies import StoreDep

router = APIRouter(prefix="/api")


@router.post("/datasets/{identifier}/interaction-data-versions", status_code=201)
def publish_interaction_data(identifier: str, payload: dict[str, Any], store: StoreDep):
    return publish(store, identifier, payload)


@router.get("/datasets/{identifier}/interaction-data-versions")
def list_interaction_data(identifier: str, store: StoreDep):
    return versions(store, identifier)


@router.get("/datasets/{identifier}/interaction-data-versions/{version_id}")
def get_interaction_data(identifier: str, version_id: str, store: StoreDep):
    return version(store, identifier, version_id)


@router.post("/datasets/{identifier}/relationship-analysis/versioned-distance")
def versioned_distance(identifier: str, payload: dict[str, Any], store: StoreDep):
    return query_versioned_distance(store, identifier, payload)
