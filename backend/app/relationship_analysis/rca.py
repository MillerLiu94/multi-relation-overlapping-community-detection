"""Build and explain one relationship concept analysis round."""
import hashlib
from rdflib import Graph

from ..formal_contexts.tables import convert_dataset
from ..lattices.results import complete
from ..validation.history import history
from .rca_diagnostics import (
    comparison_kind, diagnostics, normalize_handoff_export, round_status,
)
from .rca_input import prepare_binary_rca_input
from .rca_scaling import scale_rca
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
