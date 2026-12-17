"""Compare stage-specific relationship communities and one-round RCA results."""
from rdflib import Graph

from ..formal_contexts.tables import convert_dataset
from ..lattices.results import complete
from ..lattices.service import build, save as save_lattice
from ..ontology import inference_jobs
from .catalog import RELATION_TYPES
from .distance import symmetric_distance_matrix
from .input_provenance import inference_stage_provenance, rca_provenance_fields
from .maximal_cliques import cluster_distances
from .rca import scale_rca
from .rca_input import prepare_binary_rca_input
from .stage_evidence import STAGES, StageEvidence, job_people
from .stage_pair_results import stage_pairs
from .stage_rca_changes import stage_change_records
from .stage_weights import stage_weights
from .weights import EXAMPLE

SELECTED_TYPES = list(RELATION_TYPES)
THRESHOLD = 0.5
MINIMUM_SIZE = 3


def _context_rows(table):
    return {"attributes": table.columns, "people": [
        {"uri": row["uri"], "label": row["label"], "values": values}
        for row, values in zip(table.row_entities, table.values)
    ]}


def _shared_lattice(store, dataset_id, version, raw):
    saved = next((row for row in complete(store, dataset_id)
                  if row["version"] == version), None)
    if saved is None:
        tables = convert_dataset(raw)
        lattices = {name: build(tables[name])
                    for name in ("people", "courses", "communities")}
        saved = save_lattice(store, dataset_id, version, lattices)
    return saved


def stage_community_comparison(store, dataset_id, job_id, stages=None):
    job = inference_jobs.read_job(store, dataset_id, job_id)
    result = inference_jobs.read_result(store, dataset_id, job_id)
    available = [name for name in STAGES if name in result["stages"]]
    selected = STAGES if stages is None else stages
    if len(selected) < 2 or len(set(selected)) != len(selected):
        raise ValueError("請選擇至少兩個不同的推理階段。")
    if any(name not in available for name in selected):
        raise ValueError("選擇的推理階段不在此已完成工作中。")
    if "S0" not in selected:
        raise ValueError("階段 RCA 必須包含共用的 S0 人物初始脈絡。")
    if not result.get("raw_turtle") or "S0" not in available:
        raise ValueError("推理紀錄缺少可重建的 S0 原始輸入。")

    ordered = [name for name in STAGES if name in selected]
    raw = Graph().parse(data=result["raw_turtle"], format="turtle",
                        publicID=job.get("data_base_iri"))
    people = list(job_people(result["stages"], raw))
    summaries, tables = {}, {}
    for stage in ordered:
        summary = stage_weights(store, dataset_id, job_id, stage, include_all_pairs=True)
        if [person["id"] for person in summary["people"]] != people:
            raise ValueError("各階段人物 URI 不一致，無法建立共用對照。")
        evidence = StageEvidence(result["stages"], stage, raw, result.get("schema_turtle"))
        tables[stage] = convert_dataset(evidence.graph)["people"]
        if {row["uri"] for row in tables[stage].row_entities} != set(people):
            raise ValueError("階段人物形式脈絡與推理工作人物名單不一致。")
        summaries[stage] = summary

    base_table = tables["S0"]
    initial_context = _context_rows(base_table)
    initial_concepts = build(base_table)["concepts"]
    saved_lattice = _shared_lattice(store, dataset_id, job["data_version"], raw)
    if saved_lattice["lattices"]["people"]["concepts"] != initial_concepts:
        raise ValueError("已保存的 S0 初始概念格與推理工作 S0 形式脈絡不一致。")
    lattice_id = saved_lattice["id"]
    lattice = {
        "id": lattice_id, "data_version": saved_lattice["version"],
        "concept_count": len(initial_concepts),
    }
    stages_out = []
    for stage in ordered:
        summary = summaries[stage]
        rows, missing, pairs = stage_pairs(
            people, summary["_all_pairs"], summary["coverage"], summary["issues"],
            summary["weight_profile"]["weights"])
        matrix = symmetric_distance_matrix(people, rows)
        edges, communities, overlapping = cluster_distances(
            people, matrix, THRESHOLD, MINIMUM_SIZE, missing)
        handoff = prepare_binary_rca_input({
            "dataset_id": dataset_id, "data_version": job["data_version"],
            "coverage": summary["coverage"], "issues": summary["issues"],
            "binary_relations": {"people": people, "pairs": pairs},
        }, SELECTED_TYPES, include_partial_types=True)
        provenance = inference_stage_provenance(dataset_id, job_id, job, stage)
        reference = rca_provenance_fields(
            lattice_id, initial_concepts, job["data_version"], handoff,
            "inference_stage", provenance)
        rca = {**scale_rca(base_table, initial_concepts, handoff, MINIMUM_SIZE),
               "initial_lattice_id": lattice_id, **reference}
        stages_out.append({
            "stage": stage, "fact_state": "available", "coverage": summary["coverage"],
            "coverage_complete": all(value == "complete" for value in summary["coverage"].values()),
            "analysis_status": "insufficient_data" if missing else "complete",
            "issues": summary["issues"], "person_context": _context_rows(tables[stage]),
            "fact_counts": {kind: len(pairs[kind]) for kind in RELATION_TYPES},
            "empty_valid_types": [kind for kind, absence in
                                  handoff["binary_relations"]["absence_interpretation"].items()
                                  if not pairs[kind] and absence == 0],
            "pair_results": rows, "missing": missing, "distance_matrix": matrix,
            "retained_edge_count": edges, "communities": communities,
            "overlapping_members": overlapping, "rca": rca,
            "initial_lattice_id": lattice_id, **reference,
        })
    return {
        "format_version": 1, "dataset_id": dataset_id, "job_id": job_id,
        "data_version": job["data_version"], "available_stages": available,
        "inference_record": {key: job.get(key) for key in (
            "id", "dataset_id", "data_version", "schema_id", "schema_version",
            "schema", "mode", "rule_version", "engine", "whitelist", "created_at",
            "started_at", "finished_at", "status")},
        "people": people, "selected_types": SELECTED_TYPES,
        "weight_profile": EXAMPLE, "distance_mode": "reciprocal_sum_of_established_type_weights",
        "threshold": THRESHOLD, "minimum_size": MINIMUM_SIZE,
        "initial_context": initial_context, "initial_concepts": initial_concepts,
        "initial_lattice_id": lattice_id, "initial_lattice": lattice,
        "initial_lattice_version": job["data_version"],
        "stages": stages_out, "changes": stage_change_records(stages_out),
    }
