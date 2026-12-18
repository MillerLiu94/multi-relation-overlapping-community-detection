"""建立固定三類別快照並執行第 1 輪同步縮放。"""
from ...formal_contexts.tables import convert_dataset
from ...lattices.service import build
from .candidates import CANDIDATE_LABEL, CANDIDATE_RULE, select_candidates
from .definitions import CATEGORIES, normalize_selection
from .handoff_resolve import resolve_handoffs
from .scaling import scale_round
from .versions import content_version, lattice_version

SCALING_RULE = "synchronous_existential_round"
COMPLETE_LABEL = "第 1 輪同步縮放與一輪對照候選選取已完成"
INCOMPLETE_LABEL = "輸入不完整"


def build_snapshot(graph, dataset_id, data_version, inference_source=None,
                   initial_lattices=None, initial_lattice_id=None):
    tables = convert_dataset(graph)
    categories = [category for category in CATEGORIES
                  if tables[category].row_entities]
    if not categories:
        raise ValueError("找不到人物、課程或社團物件。")
    contexts = {category: tables[category].to_dict() for category in categories}
    objects = {
        category: [entity["uri"] for entity in tables[category].row_entities]
        for category in categories
    }
    supplied = initial_lattices or {}
    concepts_by_category, provided_ids, provided_versions = {}, {}, {}
    for category in categories:
        supplied_item = supplied.get(category)
        if supplied_item is None:
            concepts = build(tables[category])["concepts"]
        elif isinstance(supplied_item, list):
            concepts = supplied_item
        elif isinstance(supplied_item, dict):
            concepts = supplied_item.get("concepts")
            provided_ids[category] = supplied_item.get("id")
            provided_versions[category] = supplied_item.get("version")
        else:
            raise ValueError(f"{category} 初始概念格內容不相容。")
        if not isinstance(concepts, list) or not concepts:
            raise ValueError(f"{category} 初始概念格缺少概念清單。")
        covered = set()
        for concept in concepts:
            if not isinstance(concept, dict) or not {"id", "objects", "attributes"} <= concept.keys():
                raise ValueError(f"{category} 初始概念格缺少必要欄位。")
            covered.update(concept["objects"])
        if covered != set(objects[category]):
            raise ValueError(f"{category} 形式脈絡、初始概念格與物件 URI 不一致。")
        concepts_by_category[category] = concepts
    identifier = initial_lattice_id or content_version("initial-lattices-v1-", {
        "dataset_id": dataset_id, "data_version": data_version,
        "objects": objects, "contexts": contexts,
        "concepts": concepts_by_category,
    })
    lattices = {}
    for category in categories:
        concepts = concepts_by_category[category]
        version = provided_versions.get(category) or lattice_version(0, concepts)
        lattices[category] = {
            "category": category, "round": 0,
            "id": provided_ids.get(category) or f"{identifier}:{category}",
            "version": version, "data_version": data_version,
            "concepts": concepts,
        }
    if inference_source is None:
        inference_source = {
            "input_source": "fixed_rdf_snapshot", "data_version": data_version,
            "source_analysis": {
                "rule_version": None, "strategy_version": None, "schema_version": None,
            },
        }
    return {
        "dataset_id": dataset_id, "data_version": data_version,
        "inference_source": inference_source, "objects": objects,
        "contexts": contexts, "initial_lattices": lattices,
        "initial_lattice_id": identifier,
    }


def run_first_round(snapshot, handoff, selection, minimum_size=3):
    if type(minimum_size) is not int or minimum_size < 1:
        raise ValueError("最小群規模必須是正整數。")
    normalized = normalize_selection(selection)
    resolution = resolve_handoffs(handoff, snapshot["objects"], normalized)
    complete = resolution["complete"]
    result = {
        "format_version": 1,
        "dataset_id": snapshot["dataset_id"],
        "data_version": snapshot["data_version"],
        "inference_source": snapshot.get("inference_source"),
        "objects": snapshot["objects"],
        "formal_contexts": snapshot["contexts"],
        "initial_lattices": snapshot["initial_lattices"],
        "initial_lattice_id": snapshot.get("initial_lattice_id"),
        "minimum_size": minimum_size,
        "scaling_rule": SCALING_RULE,
        "candidate_rule": CANDIDATE_RULE,
        "candidate_label": CANDIDATE_LABEL,
        "selected_directions": resolution["selected_directions"],
        "pair_versions": resolution["pair_versions"],
        "diagnostics": resolution["diagnostics"],
        "reason": resolution["reason"],
        "status": "complete" if complete else "input_incomplete",
        "status_label": COMPLETE_LABEL if complete else INCOMPLETE_LABEL,
        "complete": complete,
        "input_complete": complete,
        "scaling_completed": complete,
        "candidate_selection_completed": complete,
        "rounds_executed": 1 if complete else 0,
    }
    categories = [category for category in CATEGORIES
                  if category in snapshot["objects"]]
    if not complete:
        return {
            **result, "round1": None,
            "candidates": [], "excluded_concepts": [],
        }
    scaled = scale_round(snapshot, resolution["resolved"])
    candidate_info = select_candidates(
        scaled["lattices"]["people"]["concepts"],
        len(snapshot["objects"]["people"]), minimum_size,
        scaled["contexts"]["people"]["relational_columns"])
    round1 = {
        "round": 1, "input_round": 0,
        "input_lattice_versions": {
            category: snapshot["initial_lattices"][category]["version"]
            for category in categories
        },
        "contexts": scaled["contexts"],
        "lattices": scaled["lattices"],
        "aliases": scaled["aliases"],
        "alias_index": scaled["alias_index"],
        "candidates": candidate_info["candidates"],
        "excluded_concepts": candidate_info["excluded_concepts"],
        "concept_diagnostics": candidate_info["diagnostics"],
        "candidate_label": candidate_info["candidate_label"],
        "candidate_rule": candidate_info["candidate_rule"],
    }
    return {
        **result, "round1": round1,
        "candidates": candidate_info["candidates"],
        "excluded_concepts": candidate_info["excluded_concepts"],
    }
