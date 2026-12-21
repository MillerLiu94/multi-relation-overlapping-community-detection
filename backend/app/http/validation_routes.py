"""HTTP API for dataset validation runs and their history."""
from fastapi import APIRouter

from ..validation.history import history, run
from .dependencies import StoreDep

router = APIRouter(prefix="/api/datasets")


@router.post("/{identifier}/validations", status_code=201)
def validate_dataset(identifier: str, store: StoreDep):
    return run(store, identifier)


@router.get("/{identifier}/validations")
def validation_history(identifier: str, store: StoreDep):
    return history(store, identifier)
