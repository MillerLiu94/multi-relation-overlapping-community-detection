"""Run and replay E5 within one-round RCA candidate populations."""
from collections import defaultdict

from .experiment_store import delete_run, load_run, save_run
from .experiments import create_experiment, replay_experiment
from .maximal_cliques import maximal_cliques, overlapping_members, threshold_neighbors
from .rca import run_rca
from .rca_diagnostics import comparison_kind
from .rca_scaling import SCALING_RULE

RCA_ROUNDS = 1
CANDIDATE_RULE = "新增關係屬性且非全體人物概念"
E5_ONLY_CONFIG = {
    "rca_rounds", "rca_minimum_size", "comparison_kind", "formal_e5",
    "scaling_rule", "candidate_rule",
}


def create_candidate_experiment(store, dataset_id, data_version, weight_version,
                                thresholds, minimum_size, events, start_date,
                                end_date, observation_coverage, selected_types=None,
                                interaction_data_version=None, handoff_export=None,
                                inference_job_id=None, source_stage=None):
    baseline = create_experiment(
        store, dataset_id, data_version, weight_version, thresholds, minimum_size,
        "E4", selected_types=selected_types, events=events, start_date=start_date, end_date=end_date,
        observation_coverage=observation_coverage,
        interaction_data_version=interaction_data_version,
        inference_job_id=inference_job_id, source_stage=source_stage)
    try:
        return _save(store, dataset_id, baseline, None, handoff_export=handoff_export)
    except Exception:
        delete_run(store, dataset_id, baseline["id"])
        raise


def replay_candidate_experiment(store, dataset_id, run_id):
    original = load_run(store, dataset_id, run_id)
    config = original.get("config", {})
    if config.get("mode") != "E5":
        raise ValueError("指定紀錄不是 E5 執行。")
    basis = original.get("input_basis", {})
    if (config.get("rca_rounds") != RCA_ROUNDS or basis.get("rca_rounds") != RCA_ROUNDS
            or basis.get("candidate_rule") != CANDIDATE_RULE
            or basis.get("scaling_rule") not in (None, SCALING_RULE)
            or config.get("candidate_rule") not in (None, CANDIDATE_RULE)
            or config.get("scaling_rule") not in (None, SCALING_RULE)):
        raise ValueError("保存的 RCA 輪次、縮放或候選規則不相容，無法重跑。")
    if not original.get("e4_run_id"):
        raise ValueError("E5 紀錄缺少對應的 E4 執行。")
    expected = {key: value for key, value in config.items() if key not in E5_ONLY_CONFIG}
    saved_baseline = load_run(store, dataset_id, original["e4_run_id"])
    if saved_baseline.get("config") != {**expected, "mode": "E4"}:
        raise ValueError("保存的 E5 與 E4 執行設定不一致，無法重跑。")
    minimum_size = config.get("rca_minimum_size")
    if minimum_size != config.get("minimum_size"):
        raise ValueError("保存的 RCA 最小群規模與 E4 設定不一致，無法重跑。")
    baseline = replay_experiment(store, dataset_id, saved_baseline["id"])
    return _save(store, dataset_id, baseline, run_id, basis)


def _save(store, dataset_id, baseline, parent_run_id, initial_basis=None, handoff_export=None):
    config = baseline["config"]
    if handoff_export is None and isinstance(initial_basis, dict):
        handoff_export = initial_basis.get("rca_handoff")
    rca = run_rca(
        store, dataset_id, config["selected_types"], config["minimum_size"], config["data_version"],
        config["weight_version"], config["pair_interpretation"], initial_basis=initial_basis,
        rule_version=config.get("rule_version"), strategy_version=config.get("strategy_version"),
        handoff_export=handoff_export, inference_job_id=config.get("inference_job_id"),
        source_stage=config.get("source_stage"))
    if initial_basis is not None and not _compatible_rca(initial_basis, rca):
        raise ValueError("保存的 RCA 縮放或概念結果與目前實作不相容，無法重跑。")
    if initial_basis is not None:
        saved_pair = initial_basis.get("pair_version")
        if saved_pair is not None and rca.get("pair_version") != saved_pair:
            raise ValueError("保存的逐類配對版本與目前推導結果不一致，無法重跑。")
    kind = rca.get("comparison_kind") or comparison_kind(config["selected_types"])
    formal = rca.get("formal_e5", kind == "formal")
    rca_status = rca.get("status", "complete")
    results = [_candidate_result(result, rca["candidates"], rca=rca)
               for result in baseline["results"]]
    basis = {
        **baseline["input_basis"],
        "initial_lattice_id": rca["initial_lattice_id"],
        "initial_lattice": rca.get("initial_lattice"),
        "initial_lattice_version": rca.get("initial_lattice_version"),
        "initial_concepts": rca["initial_concepts"],
        "relation_attributes": rca["relation_attributes"],
        "scaled_concepts": rca["scaled_concepts"],
        "pair_version": rca.get("pair_version"),
        "pair_input": rca.get("pair_input"),
        "inference_job_id": rca.get("inference_job_id"),
        "source_stage": rca.get("source_stage"),
        "inference_source": rca.get("inference_source"),
        "scaling_rule": rca.get("scaling_rule"),
        "rca_rounds": RCA_ROUNDS, "candidate_rule": CANDIDATE_RULE,
        "comparison_kind": kind, "formal_e5": formal,
        "rca_status": rca_status,
        "affected_types": rca.get("affected_types", []),
    }
    if handoff_export is not None:
        basis["rca_handoff"] = handoff_export
    record = {
        "format_version": 1, "dataset_id": dataset_id,
        "parent_run_id": parent_run_id, "e4_run_id": baseline["id"],
        "comparison_kind": kind, "formal_e5": formal, "rca_status": rca_status,
        "status": rca_status, "complete": rca_status == "complete",
        "config": {**config, "mode": "E5", "rca_rounds": RCA_ROUNDS,
                   "rca_minimum_size": rca["minimum_size"],
                   "comparison_kind": kind, "formal_e5": formal,
                   "scaling_rule": rca.get("scaling_rule"),
                   "candidate_rule": CANDIDATE_RULE},
        "input_basis": basis,
        "rca": rca, "e4_results": baseline["results"], "results": results,
    }
    return save_run(store, dataset_id, record)


def _compatible_rca(saved, current):
    if not isinstance(saved, dict):
        return False
    expected = saved.get("relation_attributes")
    actual = current.get("relation_attributes")
    if not isinstance(expected, list) or not isinstance(actual, list):
        return False
    if len(expected) != len(actual):
        return False
    for old, new in zip(expected, actual):
        if (not isinstance(old, dict) or not isinstance(new, dict)
                or any(old.get(field) != new.get(field) for field in old)):
            return False
    return current.get("scaled_concepts") == saved.get("scaled_concepts")


def _candidate_result(e4, candidates, rca=None):
    selected = {"selected_types": e4["selected_types"]} if "selected_types" in e4 else {}
    rca_status = (rca or {}).get("status", "complete")
    if rca_status == "input_incomplete":
        return {
            "experiment_type": "E5", "e4_threshold": e4["threshold"], **selected,
            "status": "input_incomplete", "status_label": "輸入不完整",
            "rca_status": "input_incomplete", "rca_rounds": RCA_ROUNDS,
            "reason": (rca or {}).get("reason"),
            "affected_types": (rca or {}).get("affected_types", []),
            "insufficient_types": (rca or {}).get("insufficient_types", []),
            "unknown_interpretations": (rca or {}).get("unknown_interpretations", []),
            "issues": (rca or {}).get("issues", []),
            "scaling_completed": False, "candidate_selection_completed": False,
            "communities": None, "overlapping_members": None,
            "candidate_communities": [], "excluded_communities": [],
        }
    if e4["status"] != "complete":
        return {"experiment_type": "E5", "e4_threshold": e4["threshold"], **selected,
                "status": "insufficient_data", "rca_status": rca_status,
                "communities": None, "overlapping_members": None,
                "candidate_communities": [], "excluded_communities": []}
    positions = {person: index for index, person in enumerate(e4["people"])}
    matrix = e4["distance_matrix"]
    groups = defaultdict(list)
    candidate_groups = []
    for candidate in candidates:
        members = candidate["people"]
        neighbors = threshold_neighbors(members, positions, matrix, e4["threshold"])
        for members_tuple in maximal_cliques(neighbors, e4["minimum_size"]):
            community = {"people": members_tuple, "candidate_sources": [_source(candidate)]}
            candidate_groups.append(community)
            groups[tuple(members_tuple)].append(_source(candidate))
    merged = [{"people": list(members), "candidate_sources": _unique(sources)}
              for members, sources in sorted(groups.items())]
    excluded = [dict(group, exclusion_reason="strict_subset") for group in merged
                if any(set(group["people"]) < set(other["people"]) for other in merged)]
    excluded_members = {tuple(group["people"]) for group in excluded}
    formal = [group for group in merged if tuple(group["people"]) not in excluded_members]
    e4_groups = [set(group) for group in e4["communities"]]
    if any(not any(set(group["people"]) <= parent for parent in e4_groups) for group in formal):
        raise ValueError("E5 正式群無法對應至任何 E4 極大團。")
    return {"experiment_type": "E5", "e4_threshold": e4["threshold"], **selected,
            "status": "complete", "rca_status": rca_status, "rca_rounds": RCA_ROUNDS,
            "scaling_completed": True, "candidate_selection_completed": True,
            "e4_retained_edge_count": e4["retained_edge_count"],
            "minimum_size": e4["minimum_size"], "candidate_communities": candidate_groups,
            "merged_communities": merged, "excluded_communities": excluded,
            "communities": formal,
            "overlapping_members": overlapping_members(group["people"] for group in formal)}


def _source(candidate):
    return {"candidate_id": candidate["concept_id"],
            "initial_concepts": candidate["initial_concepts"],
            "relation_attributes": candidate["relation_attributes"],
            "supporting_pairs": candidate["supporting_pairs"]}


def _unique(sources):
    result = {repr(source): source for source in sources}
    return [result[key] for key in sorted(result)]
