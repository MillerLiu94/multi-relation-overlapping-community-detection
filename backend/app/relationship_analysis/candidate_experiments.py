"""Run and replay E5 within one-round RCA candidate populations."""
from collections import defaultdict

from .experiment_store import load_run, save_run
from .experiments import create_experiment, replay_experiment
from .maximal_cliques import maximal_cliques, overlapping_members, threshold_neighbors
from .rca import run_rca


RCA_ROUNDS = 1
CANDIDATE_RULE = "新增關係屬性且非全體人物概念"


def create_candidate_experiment(store, dataset_id, data_version, weight_version,
                                thresholds, minimum_size, events, start_date,
                                end_date, observation_coverage, selected_types=None,
                                interaction_data_version=None):
    baseline = create_experiment(
        store, dataset_id, data_version, weight_version, thresholds, minimum_size,
        "E4", selected_types=selected_types, events=events, start_date=start_date, end_date=end_date,
        observation_coverage=observation_coverage,
        interaction_data_version=interaction_data_version)
    return _save(store, dataset_id, baseline, None)


def replay_candidate_experiment(store, dataset_id, run_id):
    original = load_run(store, dataset_id, run_id)
    config = original.get("config", {})
    if config.get("mode") != "E5":
        raise ValueError("指定紀錄不是 E5 執行。")
    basis = original.get("input_basis", {})
    if (config.get("rca_rounds") != RCA_ROUNDS or basis.get("rca_rounds") != RCA_ROUNDS
            or basis.get("candidate_rule") != CANDIDATE_RULE):
        raise ValueError("保存的 RCA 輪次或候選規則不相容，無法重跑。")
    if not original.get("e4_run_id"):
        raise ValueError("E5 紀錄缺少對應的 E4 執行。")
    expected = {key: value for key, value in config.items()
                if key not in {"rca_rounds", "rca_minimum_size"}}
    saved_baseline = load_run(store, dataset_id, original["e4_run_id"])
    if saved_baseline.get("config") != {**expected, "mode": "E4"}:
        raise ValueError("保存的 E5 與 E4 執行設定不一致，無法重跑。")
    minimum_size = config.get("rca_minimum_size")
    if minimum_size != config.get("minimum_size"):
        raise ValueError("保存的 RCA 最小群規模與 E4 設定不一致，無法重跑。")
    baseline = replay_experiment(store, dataset_id, saved_baseline["id"])
    return _save(store, dataset_id, baseline, run_id, basis)


def _save(store, dataset_id, baseline, parent_run_id, initial_basis=None):
    config = baseline["config"]
    rca = run_rca(
        store, dataset_id, config["selected_types"], config["minimum_size"], config["data_version"],
        config["weight_version"], config["pair_interpretation"], initial_basis=initial_basis,
        rule_version=config.get("rule_version"), strategy_version=config.get("strategy_version"),
    )
    if initial_basis is not None and any(
            rca[key] != initial_basis.get(key) for key in ("relation_attributes", "scaled_concepts")):
        raise ValueError("保存的 RCA 縮放或概念結果與目前實作不相容，無法重跑。")
    results = [_candidate_result(result, rca["candidates"])
               for result in baseline["results"]]
    record = {
        "format_version": 1, "dataset_id": dataset_id,
        "parent_run_id": parent_run_id, "e4_run_id": baseline["id"],
        "config": {**config, "mode": "E5", "rca_rounds": RCA_ROUNDS,
                   "rca_minimum_size": rca["minimum_size"]},
        "input_basis": {**baseline["input_basis"],
                        "initial_lattice_id": rca["initial_lattice_id"],
                        "initial_concepts": rca["initial_concepts"],
                        "relation_attributes": rca["relation_attributes"],
                        "scaled_concepts": rca["scaled_concepts"],
                        "rca_rounds": RCA_ROUNDS, "candidate_rule": CANDIDATE_RULE},
        "rca": rca, "e4_results": baseline["results"], "results": results,
    }
    return save_run(store, dataset_id, record)


def _candidate_result(e4, candidates):
    if e4["status"] != "complete":
        return {"experiment_type": "E5", "e4_threshold": e4["threshold"],
                "status": "insufficient_data", "communities": None,
                "overlapping_members": None,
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
    return {"experiment_type": "E5", "e4_threshold": e4["threshold"],
            "status": "complete", "e4_retained_edge_count": e4["retained_edge_count"],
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
