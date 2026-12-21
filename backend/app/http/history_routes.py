"""HTTP API for dataset validation history and snapshots."""
from fastapi import APIRouter

from ..datasets.snapshots import snapshot_versions
from ..validation.history import history
from .dependencies import StoreDep

router = APIRouter(prefix='/api/datasets')


@router.get('/{identifier}/history')
def dataset_history(identifier: str, store: StoreDep):
    validation = history(store, identifier)
    versions = snapshot_versions(store, identifier)
    return {**validation, 'versions': versions}


@router.get('/{identifier}/versions/{version}')
def dataset_version(identifier: str, version: str, store: StoreDep):
    data = store.read_snapshot(identifier, version).decode('utf-8')
    return {'version': version, 'turtle': data}
