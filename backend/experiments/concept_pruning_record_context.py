"""由正式 E5 紀錄與原始 RDF 建立可驗證的一輪 RCA 縮放後脈絡。"""
import copy
import hashlib

from rdflib import Graph

from app.formal_contexts.tables import convert_dataset
from app.relationship_analysis.rca_scaling import _augment
from concept_enumeration import ENUMERATOR_VERSION
from concept_pruning_context import (
    CONTEXT_FORMAT_VERSION, validate_context,
)

CANDIDATE_CLUSTERING_RULE = (
    "candidate_scoped_maximal_cliques_merge_same_members_exclude_strict_subset")
CANDIDATE_CLUSTERING_VERSION = "candidate-scoped-maximal-cliques-v1"


def scaled_matrix_from_bytes(source_bytes, record):
    graph = Graph().parse(data=source_bytes, format="turtle")
    table = convert_dataset(graph)["people"]
    relation_attributes = copy.deepcopy(record["rca"]["relation_attributes"])
    scaled = _augment(table, relation_attributes)
    people = [entity["uri"] for entity in scaled.row_entities]
    columns = list(scaled.columns)
    values = [list(row) for row in scaled.values]
    positions = {column: index for index, column in enumerate(columns)}
    for concept in record["rca"]["scaled_concepts"]:
        if any(attribute not in positions for attribute in concept["attributes"]):
            raise ValueError("正式 E5 概念引用了封存矩陣以外的屬性。")
        extent = sorted(
            people[index] for index, row in enumerate(values)
            if all(row[positions[attribute]] for attribute in concept["attributes"]))
        if extent != sorted(concept["objects"]):
            raise ValueError("重建的縮放矩陣與正式 E5 概念外延不一致。")
    original_columns = list(table.columns)
    by_person = {
        uri: [column for column, value in zip(original_columns, row) if value]
        for uri, row in zip(people, values)
    }
    return {
        "people": people, "columns": columns,
        "original_attributes": {
            "columns": original_columns, "by_person": by_person,
        },
        "values": values, "relation_attributes": relation_attributes,
    }


def distance_from_record(record):
    results = record["e4_results"]
    if len(results) != 1 or results[0].get("status") != "complete":
        raise ValueError("正式 E5 基準必須有單一且完整的 E4 距離結果。")
    distance = results[0]
    return {
        "people": list(distance["people"]),
        "matrix": distance["distance_matrix"],
        "threshold": distance["threshold"],
        "minimum_size": distance["minimum_size"],
        "selected_types": list(distance["selected_types"]),
        "distance_mode": distance["distance_mode"],
        "weights": dict(distance["weight_profile"]["weights"]),
        "weight_version": distance["weight_profile"]["id"],
        "algorithm_version": record["input_basis"].get(
            "algorithm_version", record["config"].get("algorithm_version")),
        "candidate_clustering_rule": CANDIDATE_CLUSTERING_RULE,
        "candidate_clustering_version": CANDIDATE_CLUSTERING_VERSION,
        "status": distance["status"],
        "retained_edge_count": distance["retained_edge_count"],
        "e4_communities": distance["communities"],
        "e4_overlapping_members": distance["overlapping_members"],
    }


def source_from_record(record):
    rca, basis, config = record["rca"], record["input_basis"], record["config"]
    return {
        "dataset_id": record["dataset_id"],
        "data_version": config["data_version"],
        "input_source": rca.get("input_source"),
        "source_stage": rca.get("source_stage"),
        "inference_job_id": rca.get("inference_job_id"),
        "inference_source": rca.get("inference_source"),
        "pair_version": rca.get("pair_version"),
        "pair_input": rca.get("pair_input"),
        "initial_lattice": {
            "id": rca.get("initial_lattice_id"),
            "version": rca.get("initial_lattice_version"),
            "concept_count": len(rca.get("initial_concepts", [])),
        },
        "rule_version": basis.get("rule_version"),
        "strategy_version": basis.get("strategy_version"),
        "schema_version": basis.get("schema_version"),
        "weight_version": config.get("weight_version"),
        "scaling_rule": rca.get("scaling_rule", config.get("scaling_rule")),
        "rca_rounds": config.get("rca_rounds"),
        "candidate_rule": basis.get("candidate_rule", config.get("candidate_rule")),
        "comparison_kind": rca.get("comparison_kind"),
        "formal_e5": record.get("formal_e5"),
    }


def settings_from_record(record, distance):
    return {
        "support_threshold": distance["minimum_size"],
        "pruning": {"enabled": False, "position": "none"},
        "enumerator_version": ENUMERATOR_VERSION,
        "candidate_rule": record["input_basis"].get(
            "candidate_rule", record["config"].get("candidate_rule")),
        "scaling_rule": record["config"].get("scaling_rule"),
        "rca_rounds": record["config"].get("rca_rounds"),
        "minimum_size": distance["minimum_size"],
        "distance_threshold": distance["threshold"],
        "candidate_clustering_rule": CANDIDATE_CLUSTERING_RULE,
        "candidate_clustering_version": CANDIDATE_CLUSTERING_VERSION,
    }


def context_from_record(record, source_bytes, baseline):
    data_version = record["config"]["data_version"]
    if hashlib.sha256(source_bytes).hexdigest() != data_version:
        raise ValueError("原始 RDF 快照雜湊與資料版本不一致。")
    distance = distance_from_record(record)
    context = {
        "format_version": CONTEXT_FORMAT_VERSION,
        "dataset_id": record["dataset_id"],
        "data_version": data_version,
        "source": source_from_record(record),
        "formal_e5_baseline": baseline,
        "matrix": scaled_matrix_from_bytes(source_bytes, record),
        "distance": distance,
        "settings": settings_from_record(record, distance),
    }
    return validate_context(context)
