"""Compare stage-specific relationship communities and one-round RCA results."""
from itertools import combinations_with_replacement

from rdflib import Graph

from ..formal_contexts.tables import convert_dataset
from ..lattices.service import build
from ..ontology import inference_jobs
from .catalog import RELATION_TYPES
from .maximal_cliques import cluster_distances
from .rca import _augment, _candidates, _relation_attributes
from .rca_input import prepare_binary_rca_input
from .stage_evidence import STAGES, StageEvidence, job_people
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


def _affected(issue, kind):
    affects = issue.get("affects")
    return affects is None or not isinstance(affects, list) or kind in affects


def _relation_state(relation, coverage, issues, kind):
    relevant = [item for item in issues if _affected(item, kind)]
    fact_state = relation["fact_status"]
    if relation["counted"]:
        status, reason = "established", None
    elif fact_state == "acquired":
        status, reason = "unknown", "已有關係事實未通過證據驗證。"
    elif coverage != "complete":
        status, reason = "unknown", f"關係涵蓋狀態為 {coverage}；未列配對不可判為不成立。"
    elif relevant:
        status, reason = "unknown", relevant[0]["message"]
    else:
        status, reason = "not_established", None
    evidence = {"facts": relation["facts"], "supporting_facts": relation["supporting_facts"]}
    return {"fact_status": fact_state, "coverage_status": coverage, "status": status,
            "weight": relation["weight"], "evidence": evidence, "reason": reason}


def _stage_pairs(people, rows, coverage, issues, weights):
    by_pair = {tuple(row["people"]): row for row in rows}
    results, matrix, missing = [], [[None] * len(people) for _ in people], []
    positions = {person: index for index, person in enumerate(people)}
    binary_pairs = {kind: [] for kind in RELATION_TYPES}
    for pair in combinations_with_replacement(people, 2):
        facts = by_pair.get(pair, {})
        relations = {kind: _relation_state(
            facts.get("relationships", {}).get(kind, {
                "fact_status": "not_acquired", "counted": False, "weight": 0,
                "facts": [], "supporting_facts": [],
            }), coverage[kind], issues, kind) for kind in RELATION_TYPES}
        if pair[0] == pair[1]:
            status, distance = "self", 0
        else:
            unknown = [kind for kind, row in relations.items() if row["status"] == "unknown"]
            established = [kind for kind, row in relations.items() if row["status"] == "established"]
            for kind in established:
                binary_pairs[kind].append(list(pair))
            if unknown:
                status, distance = "insufficient_data", None
                missing.extend({"people": list(pair), "type": kind,
                                "reason": relations[kind]["reason"]} for kind in unknown)
            elif not established:
                status, distance = "no_direct_relationship", "infinity"
            else:
                status = "calculated"
                distance = 1 / sum(weights[kind] for kind in established)
        results.append({"people": list(pair), "status": status, "distance": distance,
                        "relationships": relations})
        i, j = positions[pair[0]], positions[pair[1]]
        matrix[i][j] = matrix[j][i] = distance
    return results, matrix, missing, binary_pairs


def _rca(initial_table, initial_concepts, people, dataset_id, data_version,
         coverage, issues, pairs):
    absence = {kind: (0 if coverage[kind] == "complete"
                      and not any(_affected(issue, kind) for issue in issues)
                      else "unknown") for kind in RELATION_TYPES}
    export = {"dataset_id": dataset_id, "data_version": data_version,
              "coverage": coverage, "issues": issues, "absence_interpretation": absence,
              "binary_relations": {"people": people, "pairs": pairs}}
    handoff = prepare_binary_rca_input(export, SELECTED_TYPES)
    attributes = _relation_attributes(initial_concepts, handoff)
    scaled = build(_augment(initial_table, attributes))["concepts"]
    candidates = _candidates(scaled, attributes, len(people), MINIMUM_SIZE)
    return {"used_types": handoff["used_types"],
            "insufficient_types": handoff["insufficient_types"],
            "binary_relations": handoff["binary_relations"],
            "relation_attributes": attributes, "scaled_concepts": scaled,
            "candidates": [item for item in candidates if item["eligible"]],
            "excluded_concepts": [item for item in candidates if not item["eligible"]]}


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
    stages_out = []
    for stage in ordered:
        summary = summaries[stage]
        rows, matrix, missing, pairs = _stage_pairs(
            people, summary["_all_pairs"], summary["coverage"], summary["issues"],
            summary["weight_profile"]["weights"])
        edges, communities, overlapping = cluster_distances(
            people, matrix, THRESHOLD, MINIMUM_SIZE, missing)
        rca = _rca(base_table, initial_concepts, people, dataset_id, job["data_version"],
                   summary["coverage"], summary["issues"], pairs)
        stages_out.append({
            "stage": stage, "fact_state": "available", "coverage": summary["coverage"],
            "coverage_complete": all(value == "complete" for value in summary["coverage"].values()),
            "analysis_status": "insufficient_data" if missing else "complete",
            "issues": summary["issues"], "person_context": _context_rows(tables[stage]),
            "fact_counts": {kind: len(pairs[kind]) for kind in RELATION_TYPES},
            "empty_valid_types": [kind for kind in RELATION_TYPES
                                  if not pairs[kind] and summary["coverage"][kind] == "complete"
                                  and not any(_affected(issue, kind) for issue in summary["issues"])],
            "pair_results": rows, "missing": missing, "distance_matrix": matrix,
            "retained_edge_count": edges, "communities": communities,
            "overlapping_members": overlapping, "rca": rca,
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
        "stages": stages_out,
    }
