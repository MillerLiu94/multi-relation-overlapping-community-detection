"""建立較大合成資料並透過一輪正式 E5 取得可封存的縮放脈絡。"""
import hashlib
import shutil
import tempfile
from dataclasses import asdict
from pathlib import Path

from fastapi.testclient import TestClient

from app.datasets.store import DatasetStore
from app.generation.community_names import naming_resources as community_resources
from app.generation.course_names import naming_resources as course_resources
from app.generation.generator import GENERATOR_VERSION, generate_rdf
from app.http import routes
from app.lattices.service import create as create_lattices
from app.main import app
from concept_enumeration import run_enumeration
from concept_pruning_benchmark_cases import (
    CRITERIA, DATASET_ID, DISTANCE_THRESHOLD, MINIMUM_SIZE,
    OBSERVATION_PERIOD, SELECTED_TYPES, generation_config,
)
from concept_pruning_record_context import scaled_matrix_from_bytes
from experiment_common import write_json


def config_mapping(config):
    return {
        "students": config.students, "teachers": config.teachers,
        "overlapping_people": config.overlapping_people,
        "courses": config.courses, "communities": config.communities,
        "seed": config.seed,
        "friends": asdict(config.friends), "blood": asdict(config.blood),
        "attributes": {
            key: asdict(value) for key, value in config.attributes.items()},
        "relations": {
            key: {"source": asdict(value.source), "target": asdict(value.target)}
            for key, value in config.relations.items()},
    }


def render_dataset(config, dataset_id=DATASET_ID):
    graph = generate_rdf(config)
    text = graph.serialize(format="turtle").rstrip() + "\n"
    turtle_bytes = text.encode("utf-8")
    metadata = {
        "id": dataset_id, "generator_version": GENERATOR_VERSION,
        "config": config_mapping(config),
        "generation_status": {"friends": "generated", "blood": "generated"},
        "naming_resources": {**course_resources(), **community_resources()},
    }
    return turtle_bytes, metadata, hashlib.sha256(turtle_bytes).hexdigest()


def write_dataset_files(input_dir, dataset_id, turtle_bytes, metadata):
    input_dir = Path(input_dir)
    input_dir.mkdir(parents=True, exist_ok=True)
    turtle_path = input_dir / f"{dataset_id}.ttl"
    metadata_path = input_dir / f"{dataset_id}.json"
    turtle_path.write_bytes(turtle_bytes)
    write_json(metadata_path, metadata)
    return turtle_path, metadata_path


def _experiment_payload(data_version):
    return {
        "mode": "E5", "data_version": data_version,
        "selected_types": list(SELECTED_TYPES),
        "thresholds": [DISTANCE_THRESHOLD], "minimum_size": MINIMUM_SIZE,
        "events": [], "start_date": OBSERVATION_PERIOD[0],
        "end_date": OBSERVATION_PERIOD[1],
        "observation_coverage": "complete",
    }


def run_formal_e5(input_dir, dataset_id, store_dir):
    input_dir, store_dir = Path(input_dir), Path(store_dir)
    store = DatasetStore(store_dir)
    store.directory.mkdir(parents=True, exist_ok=True)
    for suffix in (".ttl", ".json"):
        shutil.copyfile(
            input_dir / f"{dataset_id}{suffix}",
            store.directory / f"{dataset_id}{suffix}")
    original_store = routes.store
    routes.store = store
    try:
        with TestClient(app) as client:
            base = f"/api/datasets/{dataset_id}"
            response = client.post(base + "/validations")
            if response.status_code != 201:
                raise RuntimeError(
                    f"{dataset_id} validation failed: {response.status_code} "
                    f"{response.text}")
            validation = response.json()
            if not validation["passed"]:
                raise RuntimeError(
                    f"{dataset_id} input validation failed: {validation['issues']}")
            create_lattices(store, dataset_id)
            response = client.post(
                base + "/relationship-analysis/experiments",
                json=_experiment_payload(validation["version"]))
            if response.status_code != 201:
                raise RuntimeError(
                    f"{dataset_id} formal E5 failed: {response.status_code} "
                    f"{response.text}")
            record = response.json()
    finally:
        routes.store = original_store
    record_path = (
        store.directory / "community-experiments" / dataset_id
        / f"{record['id']}.json")
    if not record_path.is_file():
        raise RuntimeError("正式 E5 紀錄未保存。")
    return {
        "record": record, "record_path": record_path,
        "validation": validation, "store": store,
    }


def _candidate_metrics(record, matrix, unpruned, pruned):
    e4 = record["e4_results"][0]
    concepts = unpruned["concepts"]
    return {
        "people": len(matrix["people"]),
        "columns": len(matrix["columns"]),
        "matrix_cells": len(matrix["people"]) * len(matrix["columns"]),
        "initial_concepts": len(record["rca"].get("initial_concepts", [])),
        "relation_attributes": len(matrix["relation_attributes"]),
        "retained_concepts": len(concepts),
        "pruned_branches": pruned["counts"]["pruned_branches"],
        "candidate_count": len(record["rca"].get("candidates", [])),
        "low_support_concept_count": sum(
            1 for row in concepts if len(row["extent"]) < MINIMUM_SIZE),
        "nonempty_low_support_concept_count": sum(
            1 for row in concepts
            if 0 < len(row["extent"]) < MINIMUM_SIZE),
        "e4_community_count": len(e4.get("communities", [])),
        "overlapping_member_count": len(e4.get("overlapping_members", [])),
    }


def _eligibility(metrics):
    reasons = []
    if metrics["people"] <= CRITERIA["minimum_people_exclusive"]:
        reasons.append("not_larger_than_six_people")
    if (CRITERIA["requires_prunable_branches"]
            and metrics["pruned_branches"] < CRITERIA["minimum_pruned_branches"]):
        reasons.append("no_prunable_branches")
    if (CRITERIA["requires_nonempty_candidates"]
            and metrics["candidate_count"] < CRITERIA["minimum_candidates"]):
        reasons.append("empty_candidates")
    return reasons


def evaluate_candidate(spec):
    config = generation_config(spec)
    turtle_bytes, metadata, data_version = render_dataset(config)
    with tempfile.TemporaryDirectory(prefix="apriori-benchmark-") as temporary:
        root = Path(temporary)
        input_dir = root / "inputs"
        write_dataset_files(input_dir, DATASET_ID, turtle_bytes, metadata)
        ran = run_formal_e5(input_dir, DATASET_ID, root / "records")
    record = ran["record"]
    matrix = scaled_matrix_from_bytes(turtle_bytes, record)
    unpruned = run_enumeration(
        matrix["people"], matrix["columns"], matrix["values"])
    pruned = run_enumeration(
        matrix["people"], matrix["columns"], matrix["values"],
        minimum_support=MINIMUM_SIZE)
    metrics = _candidate_metrics(record, matrix, unpruned, pruned)
    reasons = _eligibility(metrics)
    entry = {
        "key": spec["key"], "label": spec.get("label", spec["key"]),
        "config": config_mapping(config), "data_version": data_version,
        "metrics": metrics, "eligible": not reasons,
        "rejection_reasons": reasons,
    }
    return {"entry": entry, "turtle_bytes": turtle_bytes, "metadata": metadata}
