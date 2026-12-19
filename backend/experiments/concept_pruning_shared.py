"""剪枝對照的共用輸入指紋、設定與分支計數核對。"""
import hashlib
import json

from concept_enumeration import PRUNING_POSITION
from concept_pruning_identities import result_concepts


def prefixed_checks(prefix, checks):
    return {
        f"{prefix}{key}": bool(value)
        for key, value in (checks or {}).items()
    }


def _digest(value):
    text = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def shared_inputs(context, context_record=None):
    matrix = context.get("matrix") or {}
    distance = context.get("distance") or {}
    source = context.get("source") or {}
    return {
        "context_sha256": (context_record or {}).get("sha256"),
        "dataset_id": context.get("dataset_id"),
        "data_version": context.get("data_version"),
        "source_stage": source.get("source_stage"),
        "input_source": source.get("input_source"),
        "matrix_sha256": _digest(matrix),
        "matrix_people_count": len(matrix.get("people") or []),
        "matrix_columns_count": len(matrix.get("columns") or []),
        "distance_sha256": _digest(distance),
        "distance_threshold": distance.get("threshold"),
        "minimum_size": distance.get("minimum_size"),
        "support_threshold": distance.get("minimum_size"),
        "support_threshold_rule": "minimum_size",
        "clustering": {
            "threshold": distance.get("threshold"),
            "minimum_size": distance.get("minimum_size"),
            "algorithm_version": distance.get("algorithm_version"),
            "candidate_clustering_rule": distance.get(
                "candidate_clustering_rule"),
            "candidate_clustering_version": distance.get(
                "candidate_clustering_version"),
        },
    }


def settings_checks(context, unpruned, pruned, threshold):
    u_settings = unpruned.get("settings") or {}
    p_settings = pruned.get("settings") or {}
    u_enum = unpruned.get("enumeration") or {}
    p_enum = pruned.get("enumeration") or {}
    context_settings = context.get("settings") or {}
    shared_fields = (
        "enumerator_version", "candidate_rule", "scaling_rule", "rca_rounds",
        "minimum_size", "distance_threshold", "candidate_clustering_rule",
        "candidate_clustering_version",
    )
    return {
        "context_support_threshold_equals_minimum_size": (
            context_settings.get("support_threshold") == threshold),
        "groups_share_non_pruning_settings": (
            all(u_settings.get(field) == p_settings.get(field)
                for field in shared_fields)
            and all(
                u_settings.get(field) == context_settings.get(field)
                for field in shared_fields if field in context_settings)
        ),
        "pruned_threshold_equals_minimum_size": (
            p_settings.get("support_threshold") == threshold
            and (p_settings.get("pruning") or {}).get("threshold") == threshold
            and (p_settings.get("pruning") or {}).get("threshold_source")
            == "minimum_size"
        ),
        "pruned_uses_minimum_size_for_support": (
            p_enum.get("minimum_support") == threshold
            and p_enum.get("pruning_enabled") is True
            and p_enum.get("pruning_position") == PRUNING_POSITION
        ),
        "unpruned_has_no_pruning": (
            u_enum.get("pruning_enabled") is False
            and u_enum.get("minimum_support") is None
            and (u_enum.get("pruning_records") or []) == []
            and (u_settings.get("pruning") or {}).get("enabled") is False
        ),
        "same_enumerator_version": (
            bool(u_enum.get("enumerator_version"))
            and u_enum.get("enumerator_version")
            == p_enum.get("enumerator_version")
            == u_settings.get("enumerator_version")
            == p_settings.get("enumerator_version")
        ),
    }


def count_checks(unpruned, pruned):
    u_enum = unpruned.get("enumeration") or {}
    p_enum = pruned.get("enumeration") or {}
    u_counts = u_enum.get("counts") or {}
    p_counts = p_enum.get("counts") or {}
    u_records = u_enum.get("pruning_records") or []
    p_records = p_enum.get("pruning_records") or []
    u_retained = len(result_concepts(unpruned))
    p_retained = len(result_concepts(pruned))
    return {
        "unpruned_branch_counts_consistent": (
            u_counts.get("retained_concepts") == u_retained
            and u_counts.get("pruned_branches") == 0 == len(u_records)
            and u_counts.get("visited_branches") == u_retained
        ),
        "pruned_branch_counts_consistent": (
            p_counts.get("retained_concepts") == p_retained
            and p_counts.get("pruned_branches") == len(p_records)
            and p_counts.get("visited_branches") == p_retained + len(p_records)
        ),
    }
