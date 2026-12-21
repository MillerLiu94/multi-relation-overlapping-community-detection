"""HTTP API for ontology schema, relationship rules, and relationship history."""
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from ..ontology.rule_history import available_rule_versions, schema_for
from ..relationship_analysis.history import person_relationship_history
from .dependencies import StoreDep

router = APIRouter(prefix="/api")
SCHEMA_PATH = Path(__file__).resolve().parents[1] / "ontology" / "schema.ttl"


@router.get("/schema")
def get_schema():
    return Response(SCHEMA_PATH.read_text(encoding="utf-8-sig"), media_type="text/turtle")


@router.get("/person-relationship-rules")
def get_person_relationship_rules():
    return available_rule_versions()


@router.get("/person-relationship-rules/{rule_version}/schema")
def get_person_relationship_schema(rule_version: str):
    try:
        turtle = schema_for(rule_version)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    return {"rule_version": rule_version, "turtle": turtle}


@router.get("/datasets/{identifier}/person-relationships")
def get_person_relationships(identifier: str, store: StoreDep,
                             rule_version: str | None = None,
                             data_version: str | None = None):
    return person_relationship_history(store, identifier, rule_version, data_version)
