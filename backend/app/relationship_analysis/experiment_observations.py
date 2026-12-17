"""Load versioned interaction observations and describe frequency input bases."""
from .versioned_distance import load_experiment_observation


def versioned_observation(store, dataset_id, analysis, config, original=None):
    observation = load_experiment_observation(
        store, dataset_id, analysis, config["interaction_data_version"],
        config.get("observation_period", {}), config["selected_types"])
    saved = (original or {}).get("input_basis", {}).get("frequency_observation", {})
    if saved and (saved.get("interaction_data_version") != observation["interaction_data_version"]
                  or saved.get("observation_coverage") != observation["observation_coverage"]
                  or saved.get("period") != observation["period"]):
        raise ValueError("保存的互動事件涵蓋判讀依據已變更，無法重跑。")
    return observation


def frequency_basis(config, observation):
    if observation:
        return {"period": observation["period"],
                "coverage_basis": "interaction_data_version_pair_period",
                "interaction_data_version": observation["interaction_data_version"],
                "event_period": observation["event_period"],
                "observation_coverage": observation["observation_coverage"],
                "event_relationship_issues": observation["event_relationship_issues"],
                "counting_rule": "每筆事件依其單一 primary_type，在共同觀察期間內計一次。"}
    return {"period": config["observation_period"],
            "coverage": config["observation_coverage"],
            "counting_rule": "每筆事件依其單一 primary_type，在共同觀察期間內計一次。"}
