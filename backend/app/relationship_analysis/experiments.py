"""Run, preserve, and replay standard E3 threshold experiments."""
import hashlib
from datetime import datetime, timezone

from ..ontology.rule_history import LATEST_RULE_VERSION, schema_for
from .catalog import STRATEGY_VERSION
from .catalog import RELATION_TYPES
from .communities import detect_communities
from .distance import normalize_frequency_config
from .experiment_observations import (
    frequency_basis as _frequency_basis, versioned_observation as _versioned_observation,
)
from .experiment_store import load_run, save_run
from .frequency_communities import detect_frequency_communities
from .input_provenance import (
    apply_stage_analysis, load_inference_stage_input, resolve_stage_input,
)
from .service import analyze

ALGORITHM_VERSION = "maximal-cliques-v1"
E3_TYPES = ["R1", "R2", "R3", "R4"]


def _analysis(store, dataset_id, config, basis=None):
    result = analyze(
        store, dataset_id, config["data_version"], config["weight_version"],
        basis, config["rule_version"], config["strategy_version"],
    )
    if result["schema_version"] != config["schema_version"]:
        raise ValueError("保存的 Schema 版本與目前實作不相容，無法重跑。")
    return result


def _results(analysis, config, observation=None):
    mode = config.get("mode", "E3")
    distance_mode = config.get(
        "distance_mode", "reciprocal_sum_of_established_type_weights")
    if distance_mode == "non_frequency_weighted":
        distance_mode = "reciprocal_sum_of_established_type_weights"
    selected = config["selected_types"]
    type_sets = [[kind] for kind in selected] if mode == "E1" else [selected]
    detect = detect_frequency_communities if mode == "E4" else detect_communities
    return [
        {**(detect(analysis, kinds, threshold, config["minimum_size"], config,
                   observation)
            if mode == "E4" else detect(analysis, kinds, threshold,
                                        config["minimum_size"], distance_mode)),
         **({"experiment_type": kinds[0]} if mode == "E1" else {})}
        for kinds in type_sets for threshold in config["thresholds"]
    ]


def _record(dataset_id, analysis, config, results, parent_run_id=None, observation=None):
    record = {
        "format_version": 1, "dataset_id": dataset_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "parent_run_id": parent_run_id, "config": config, "results": results,
        "input_basis": {
            "data_version": analysis["data_version"],
            "schema_version": analysis["schema_version"],
            "rule_version": analysis["rule_version"],
            "strategy_version": analysis["strategy_version"],
            "coverage_basis": analysis["coverage_basis"],
            "coverage": analysis["coverage"],
            "absence_interpretation": analysis["absence_interpretation"],
            "issues": analysis["issues"],
            "weight_profile": analysis["weight_profile"],
            "selected_types": config["selected_types"],
            "distance_mode": config["distance_mode"],
            "algorithm_version": ALGORITHM_VERSION,
            **({"frequency_observation": _frequency_basis(config, observation)}
               if config.get("mode") == "E4" else {}),
            **({"inference_source": analysis["inference_source"],
                "inference_job_id": analysis["inference_source"]["job_id"],
                "source_stage": analysis["inference_source"]["stage"],
                "pair_version": analysis["pair_version"]}
               if "inference_source" in analysis else {}),
        },
    }
    if config.get("mode") == "E4":
        baseline = {**config, "mode": "E3",
                    "distance_mode": "reciprocal_sum_of_established_type_weights"}
        record["comparison_results"] = _results(analysis, baseline)
    return record


def create_experiment(store, dataset_id, data_version, weight_version, thresholds,
                      minimum_size, mode="E3", selected_types=None, events=None,
                      start_date=None, end_date=None, observation_coverage=None,
                      interaction_data_version=None, inference_job_id=None,
                      source_stage=None):
    if mode not in {"E1", "E2", "E3", "E4"}:
        raise ValueError("experiment 必須為 E1、E2、E3 或 E4。")
    if (inference_job_id or source_stage) and mode != "E4":
        raise ValueError("推理來源只適用於 E4、E5 實驗。")
    stage_export, provenance, data_version = resolve_stage_input(
        store, dataset_id, inference_job_id, source_stage, data_version)
    if interaction_data_version is not None and mode != "E4":
        raise ValueError("互動事件資料版本只適用於 E4、E5 頻率實驗。")
    selected = E3_TYPES if selected_types is None else selected_types
    if not selected or any(kind not in RELATION_TYPES for kind in selected):
        raise ValueError("selected_types 必須包含有效的關係類型（R1–R4）。")
    selected = [kind for kind in E3_TYPES if kind in selected]
    config = {
        "data_version": data_version, "weight_version": weight_version,
        "rule_version": LATEST_RULE_VERSION, "strategy_version": STRATEGY_VERSION,
        "schema_version": hashlib.sha256(
            schema_for(LATEST_RULE_VERSION).encode("utf-8")).hexdigest(),
        "selected_types": selected, "mode": mode,
        "scope": "standard" if selected == E3_TYPES else "narrowed",
        "distance_mode": {
            "E1": "single_type_unit",
            "E2": "reciprocal_established_type_count",
            "E3": "reciprocal_sum_of_established_type_weights",
            "E4": "frequency_weighted_reciprocal_sum_of_type_weights",
        }[mode],
        "thresholds": [1.0] if mode == "E1" else thresholds,
        "minimum_size": minimum_size,
        "algorithm_version": ALGORITHM_VERSION,
    }
    if mode == "E4":
        if interaction_data_version is not None:
            if events:
                raise ValueError("指定互動事件資料版本時，請勿同時提交內嵌 events。")
            normalized = normalize_frequency_config([], start_date, end_date, "unknown")
            config["observation_period"] = normalized["observation_period"]
            config["interaction_data_version"] = interaction_data_version
        else:
            config.update(normalize_frequency_config(events, start_date, end_date,
                                                    observation_coverage))
    analysis = _analysis(store, dataset_id, config)
    if provenance is not None:
        analysis = apply_stage_analysis(analysis, stage_export, provenance)
    observation = (_versioned_observation(store, dataset_id, analysis, config)
                   if interaction_data_version is not None else None)
    config["data_version"] = analysis["data_version"]
    config["weight_version"] = analysis["weight_profile"]["id"]
    config["coverage_basis"] = analysis["coverage_basis"]
    config["pair_interpretation"] = {
        "dataset_id": dataset_id,
        "data_version": analysis["data_version"],
        "coverage": analysis["coverage"],
        "absence_interpretation": analysis["absence_interpretation"],
        "issues": analysis["issues"],
    }
    if provenance is not None:
        config["inference_job_id"] = provenance["job_id"]
        config["source_stage"] = provenance["stage"]
    return save_run(store, dataset_id, _record(
        dataset_id, analysis, config, _results(analysis, config, observation),
        observation=observation))


def replay_experiment(store, dataset_id, run_id):
    original = load_run(store, dataset_id, run_id)
    config = original.get("config", {})
    basis = original.get("config", {}).get("pair_interpretation")
    if config.get("algorithm_version") != ALGORITHM_VERSION:
        raise ValueError("保存的演算法版本目前不相容，無法重跑。")
    analysis = _analysis(store, dataset_id, config, basis)
    if analysis["weight_profile"] != original["input_basis"].get("weight_profile"):
        raise ValueError("保存的權重版本內容不符，無法重跑。")
    if config.get("inference_job_id"):
        stage_export, provenance = load_inference_stage_input(
            store, dataset_id, config["inference_job_id"], config.get("source_stage"))
        if provenance["data_version"] != config["data_version"]:
            raise ValueError("保存的推理來源資料版本與快照不一致，無法重跑。")
        saved_source = original.get("input_basis", {}).get("inference_source")
        if saved_source is not None and saved_source != provenance:
            raise ValueError("保存的推理來源紀錄與目前實作不相容，無法重跑。")
        analysis = apply_stage_analysis(analysis, stage_export, provenance)
        saved_pair = original.get("input_basis", {}).get("pair_version")
        if saved_pair is not None and analysis["pair_version"] != saved_pair:
            raise ValueError("保存的逐類配對版本與目前推導結果不一致，無法重跑。")
    observation = (_versioned_observation(store, dataset_id, analysis, config, original)
                   if config.get("interaction_data_version") else None)
    results = _results(analysis, config, observation)
    _preserve_legacy_result_schema(original.get("results") or [], results)
    record = _record(dataset_id, analysis, config, results, run_id, observation)
    saved_basis = original.get("input_basis") or {}
    if "coverage_basis" in saved_basis:
        record["input_basis"]["coverage_basis"] = saved_basis["coverage_basis"]
    return save_run(store, dataset_id, record)


def _preserve_legacy_result_schema(original_results, replay_results):
    for original, replay in zip(original_results, replay_results):
        if "event_relationship_issues" not in original:
            replay.pop("event_relationship_issues", None)
