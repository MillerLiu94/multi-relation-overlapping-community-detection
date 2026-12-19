"""未剪枝與剪枝兩組共用的有效設定與欄位清單。"""
from concept_enumeration import PRUNING_POSITION

SUPPORT_THRESHOLD_RULE = "minimum_size"
SHARED_SETTING_FIELDS = (
    "enumerator_version",
    "candidate_rule",
    "scaling_rule",
    "rca_rounds",
    "minimum_size",
    "distance_threshold",
    "candidate_clustering_rule",
    "candidate_clustering_version",
)


def group_settings(context, pruning):
    distance = context["distance"]
    settings = context["settings"]
    threshold = distance["minimum_size"]
    pruning_settings = (
        {
            "enabled": True,
            "position": PRUNING_POSITION,
            "threshold": threshold,
            "threshold_source": SUPPORT_THRESHOLD_RULE,
        }
        if pruning
        else {"enabled": False, "position": "none"}
    )
    return {
        **settings,
        "support_threshold": threshold if pruning else settings.get(
            "support_threshold", threshold),
        "pruning": pruning_settings,
        "minimum_size": threshold,
        "distance_threshold": distance["threshold"],
    }
