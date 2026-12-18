"""候選、別名與支持配對的共用彙整及摘要格式。"""
from three_context_rules import names, short

CATEGORY_LABELS = {"people": "人物", "courses": "課程", "communities": "社團"}


def alias_pairs(alias):
    return {
        short(obj): sorted(
            (short(pair[0]), short(pair[1])) for pair in pairs)
        for obj, pairs in alias["supporting_pairs_by_object"].items()
    }


def candidate_member_pairs(candidate):
    per_member = {}
    for per_object in candidate["supporting_pairs_by_alias"].values():
        for obj, pairs in per_object.items():
            per_member.setdefault(short(obj), set()).update(
                (short(pair[0]), short(pair[1])) for pair in pairs)
    return {member: sorted(pairs) for member, pairs in per_member.items()}


def alias_brief(alias):
    target = names(alias.get("target_extent") or [])
    category = CATEGORY_LABELS.get(
        alias["target_category"], alias["target_category"])
    return (
        f"{alias['relation_type']}:{alias['direction']}→"
        f"{category}[{target}]")


def pair_text(pairs):
    if not pairs:
        return "無"
    return "、".join(
        f"{short(pair[0])}–{short(pair[1])}" for pair in pairs)
