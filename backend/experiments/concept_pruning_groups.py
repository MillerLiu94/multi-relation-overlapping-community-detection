"""未剪枝與剪枝兩組結果的固定名稱與存取輔助。"""
GROUP_NAMES = ("unpruned", "pruned")


def paired_groups(unpruned, pruned):
    return dict(zip(GROUP_NAMES, (unpruned, pruned)))


def group_pair(groups):
    groups = groups if isinstance(groups, dict) else {}
    return groups.get("unpruned") or {}, groups.get("pruned") or {}


def enumeration_of(group):
    return (group or {}).get("enumeration") or {}


def counts_of(group):
    return enumeration_of(group).get("counts") or {}


def pruning_records_of(group):
    return enumeration_of(group).get("pruning_records") or []


def group_counts(groups):
    groups = groups if isinstance(groups, dict) else {}
    return {name: counts_of(groups.get(name)) for name in GROUP_NAMES}


def group_record_counts(groups):
    groups = groups if isinstance(groups, dict) else {}
    return {
        name: len(pruning_records_of(groups.get(name)))
        for name in GROUP_NAMES
    }
