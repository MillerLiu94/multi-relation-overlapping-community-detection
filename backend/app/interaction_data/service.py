"""Publish, list, and retrieve snapshot-bound interaction-data versions."""
from rdflib import Graph, RDF

from ..generation.vocabulary import FOAF
from .store import list_versions, load_version, save_version
from .validation import normalize_payload


def publish(store, dataset_id, payload):
    version = payload.get("data_version") if isinstance(payload, dict) else None
    if not isinstance(version, str):
        raise ValueError("data_version 必須指定確切 RDF 快照版本。")
    data = store.read_snapshot(dataset_id, version)
    try:
        graph = Graph().parse(data=data, format="turtle")
    except Exception as error:
        raise ValueError("指定 RDF 快照無法解析為人物資料。") from error
    people = {str(person) for person in graph.subjects(RDF.type, FOAF.Person)}
    content = normalize_payload(payload, people)
    return save_version(store, dataset_id, content)


def versions(store, dataset_id):
    store.load(dataset_id)
    return {"dataset_id": dataset_id, "versions": list_versions(store, dataset_id)}


def version(store, dataset_id, identifier):
    store.load(dataset_id)
    return load_version(store, dataset_id, identifier)
