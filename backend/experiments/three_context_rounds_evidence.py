"""候選與別名支持配對的共用彙整。"""
from three_context_rules import short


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
