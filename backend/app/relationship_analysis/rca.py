"""Build and explain one relationship concept analysis round."""
import hashlib
from rdflib import Graph

from ..formal_contexts.tables import BinaryTable, convert_dataset
from ..lattices.results import complete
from ..lattices.service import build
from ..validation.history import history
from .rca_diagnostics import (
    comparison_kind, diagnostics, normalize_handoff_export, round_status,
)
from .rca_input import prepare_binary_rca_input
from .service import analyze


def run_rca(store, dataset_id, selected_types, minimum_size, data_version=None,
            weight_version=None, coverage_export=None, *, initial_basis=None,
            rule_version=None, strategy_version=None, handoff_export=None):
    checked = history(store, dataset_id)
    version = data_version or checked["current_version"]
    if data_version is None and (not checked["latest"] or not checked["latest"]["passed"]):
        raise ValueError("目前資料版本必須先通過檢查。")
    source = store.directory / "versions" / dataset_id / f"{version}.ttl"
    try:
        data = source.read_bytes()
    except OSError as error:
        raise FileNotFoundError(version) from error
    if hashlib.sha256(data).hexdigest() != version:
        raise ValueError("保存的 RDF 快照與版本識別不符。")
    if not any(item["version"] == version and item["passed"] for item in checked["history"]):
        raise ValueError("指定資料版本尚無通過驗證的紀錄。")

    initial_id, initial_concepts = _initial_lattice(store, dataset_id, version, initial_basis)
    analysis = analyze(store, dataset_id, version, weight_version, coverage_export,
                       rule_version, strategy_version)
    selected = list(dict.fromkeys(selected_types))
    formal = comparison_kind(selected) == "formal"
    export = (normalize_handoff_export(handoff_export, dataset_id, version, analysis)
              if handoff_export is not None else analysis)
    handoff = prepare_binary_rca_input(
        export, selected, require_explicit_absence=formal)
    graph = Graph().parse(data=data, format="turtle")
    people = convert_dataset(graph)["people"]
    identities = [item["uri"] for item in people.row_entities]
    initial_people = set()
    for concept in initial_concepts:
        if not isinstance(concept.get("objects"), list):
            raise ValueError("人物初始概念格缺少有效成員清單。")
        initial_people.update(concept["objects"])
    if set(handoff["binary_relations"]["people"]) != set(identities) or initial_people != set(identities):
        raise ValueError("人物形式脈絡、初始概念格與配對交接的人物 URI 不一致。")

    kind = comparison_kind(handoff["selected_types"])
    info = diagnostics(handoff, export)
    base = {
        "dataset_id": dataset_id, "data_version": version,
        "initial_lattice_id": initial_id,
        "selected_types": handoff["selected_types"],
        "minimum_size": minimum_size,
        "initial_concepts": initial_concepts,
        "input_source": "supplied_handoff" if handoff_export is not None else "snapshot_analysis",
    }
    if kind == "formal" and handoff["insufficient_types"]:
        return {
            **base, **round_status(kind, False), **info,
            "used_types": [],
            "binary_relations": handoff["binary_relations"],
            "relation_attributes": [], "scaled_concepts": [],
            "candidates": [], "excluded_concepts": [],
        }
    return {
        **base, **round_status(kind, True), **info,
        **scale_rca(people, initial_concepts, handoff, minimum_size),
        "insufficient_types": info["insufficient_types"],
    }


def scale_rca(table, initial_concepts, handoff, minimum_size):
    relation_attributes = _relation_attributes(initial_concepts, handoff)
    scaled_concepts = build(_augment(table, relation_attributes))["concepts"]
    candidate_concepts = _candidates(
        scaled_concepts, relation_attributes, len(table.row_entities), minimum_size)
    return {
        "used_types": handoff["used_types"],
        "insufficient_types": handoff["insufficient_types"],
        "binary_relations": handoff["binary_relations"],
        "relation_attributes": relation_attributes,
        "scaled_concepts": scaled_concepts,
        "candidates": [item for item in candidate_concepts if item["eligible"]],
        "excluded_concepts": [item for item in candidate_concepts if not item["eligible"]],
    }


def _initial_lattice(store, dataset_id, version, saved):
    if saved is not None:
        if not isinstance(saved, dict):
            raise ValueError("保存的人物初始概念格內容不相容。")
        identifier = saved.get("initial_lattice_id")
        concepts = saved.get("initial_concepts")
        if not isinstance(identifier, str) or not identifier or not isinstance(concepts, list) or not concepts:
            raise ValueError("實驗紀錄缺少原始人物初始概念格。")
        if any(not isinstance(row, dict) or not {"id", "objects", "attributes"} <= row.keys()
               or not isinstance(row["objects"], list) or not isinstance(row["attributes"], list)
               for row in concepts):
            raise ValueError("保存的人物初始概念格內容不相容。")
        return identifier, concepts
    initial = next((item for item in complete(store, dataset_id) if item["version"] == version), None)
    if initial is None:
        raise ValueError("目前資料版本尚無已完成的人物初始概念格。")
    return initial["id"], initial["lattices"]["people"]["concepts"]


def _relation_attributes(concepts, handoff):
    pairs = handoff["binary_relations"]["pairs"]
    result = []
    for concept in concepts:
        extent = set(concept["objects"])
        for kind in handoff["used_types"]:
            directed = [direction for pair in pairs[kind]
                        for direction in (pair, pair[::-1])]
            supporting = [pair for pair in directed if pair[1] in extent]
            result.append({
                "id": f"rca:{concept['id']}:{kind}",
                "initial_concept_id": concept["id"], "type": kind,
                "objects": sorted({pair[0] for pair in supporting}),
                "supporting_pairs": sorted({tuple(pair) for pair in supporting}),
            })
    for attribute in result:
        attribute["supporting_pairs"] = [list(pair) for pair in attribute["supporting_pairs"]]
    return result


def _augment(table, relation_attributes):
    people = [item["uri"] for item in table.row_entities]
    values = [list(row) for row in table.values]
    for row, person in zip(values, people):
        row.extend(int(person in attribute["objects"]) for attribute in relation_attributes)
    columns = table.columns + [item["id"] for item in relation_attributes]
    return BinaryTable(table.rows, columns, values, table.row_entities, table.column_entities)


def _candidates(concepts, relation_attributes, population_size, minimum_size):
    by_id = {item["id"]: item for item in relation_attributes}
    result = []
    for concept in concepts:
        sources = [by_id[item] for item in concept["attributes"] if item in by_id]
        members = sorted(concept["objects"])
        if not sources and len(members) != population_size:
            continue
        result.append({
            "concept_id": concept["id"], "people": members,
            "relation_attributes": [item["id"] for item in sources],
            "initial_concepts": sorted({item["initial_concept_id"] for item in sources}),
            "supporting_pairs": sorted({tuple(pair) for item in sources
                                         for pair in item["supporting_pairs"]
                                         if pair[0] in members}),
            "eligible": len(members) >= minimum_size and len(members) < population_size,
            "exclusion_reason": (
                "covers_all_people" if len(members) == population_size else
                "below_minimum_size" if len(members) < minimum_size else None),
        })
    for candidate in result:
        candidate["supporting_pairs"] = [list(pair) for pair in candidate["supporting_pairs"]]
    return result
