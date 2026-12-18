"""比較第 1 輪與固定點人物候選，按人物 URI 集合辨識差異。"""
NOT_COMPARABLE_LABEL = "不可比較"
CANDIDATE_STATUS_LABELS = {
    "changed": "有差異", "unchanged": "無差異",
    "not_comparable": NOT_COMPARABLE_LABEL,
}


def candidate_key(candidate):
    people = (candidate["people"] if "people" in candidate
              else candidate["extent"])
    return tuple(sorted(set(people)))


def canonical_candidate(candidate):
    result = dict(candidate)
    people = list(candidate_key(candidate))
    result["extent"] = people
    result["people"] = people
    return result


def _set_changes(before, after):
    old, new = set(before or []), set(after or [])
    return {
        "round1": sorted(old), "fixed_point": sorted(new),
        "added": sorted(new - old), "removed": sorted(old - new),
        "unchanged": sorted(old & new), "changed": old != new,
    }


def _canonical_pairs(mapping):
    result = {}
    for obj in sorted(mapping or {}):
        pairs = sorted({tuple(pair) for pair in (mapping[obj] or [])})
        result[obj] = [list(pair) for pair in pairs]
    return result


def _pair_set(mapping):
    return {tuple(pair) for pairs in mapping.values() for pair in pairs}


def _pair_list(pairs):
    return [list(pair) for pair in sorted(pairs)]


def _pair_delta(before, after):
    old, new = _pair_set(before), _pair_set(after)
    return _pair_list(new - old), _pair_list(old - new)


def _aggregate_pairs(candidate):
    aggregated = {}
    aliases = candidate.get("supporting_pairs_by_alias") or {}
    for per_object in aliases.values():
        for obj, pairs in _canonical_pairs(per_object).items():
            aggregated.setdefault(obj, []).extend(pairs)
    return _canonical_pairs(aggregated)


def _supporting_pairs_by_alias(round1, fixed):
    old_map = round1.get("supporting_pairs_by_alias") or {}
    new_map = fixed.get("supporting_pairs_by_alias") or {}
    changes = {}
    for alias_id in sorted(set(old_map) | set(new_map)):
        before = _canonical_pairs(old_map.get(alias_id) or {})
        after = _canonical_pairs(new_map.get(alias_id) or {})
        added, removed = _pair_delta(before, after)
        changes[alias_id] = {
            "round1": before, "fixed_point": after,
            "added": added, "removed": removed,
            "changed": bool(added or removed) or before != after,
            "round1_present": alias_id in old_map,
            "fixed_point_present": alias_id in new_map,
        }
    return changes


def _supporting_pairs_change(round1, fixed):
    before = _aggregate_pairs(round1)
    after = _aggregate_pairs(fixed)
    added, removed = _pair_delta(before, after)
    return {
        "round1": before, "fixed_point": after,
        "added": added, "removed": removed,
        "unchanged": _pair_list(_pair_set(before) & _pair_set(after)),
        "changed": bool(added or removed),
    }


def _same_member_entry(key, round1, fixed):
    intent = _set_changes(round1.get("intent"), fixed.get("intent"))
    aliases = _set_changes(
        round1.get("source_aliases"), fixed.get("source_aliases"))
    pair_changes = _supporting_pairs_by_alias(round1, fixed)
    supporting_pairs = _supporting_pairs_change(round1, fixed)
    evidence_changed = (
        intent["changed"] or aliases["changed"]
        or any(item["changed"] for item in pair_changes.values())
        or supporting_pairs["changed"])
    return {
        "people": list(key), "members_same": True,
        "round1_candidate": canonical_candidate(round1),
        "fixed_point_candidate": canonical_candidate(fixed),
        "intent": intent, "source_aliases": aliases,
        "supporting_pairs_by_alias": pair_changes,
        "supporting_pairs": supporting_pairs,
        "evidence_changed": evidence_changed,
    }


def compare_round_candidates(round1_candidates, fixed_point_candidates):
    round1 = {candidate_key(item): item for item in round1_candidates}
    fixed = {candidate_key(item): item for item in fixed_point_candidates}
    added_keys = sorted(fixed.keys() - round1.keys())
    removed_keys = sorted(round1.keys() - fixed.keys())
    same_keys = sorted(round1.keys() & fixed.keys())
    added = [canonical_candidate(fixed[key]) for key in added_keys]
    removed = [canonical_candidate(round1[key]) for key in removed_keys]
    same_members = [
        _same_member_entry(key, round1[key], fixed[key]) for key in same_keys]
    changed = bool(
        added or removed
        or any(item["evidence_changed"] for item in same_members))
    status = "changed" if changed else "unchanged"
    return {
        "status": status,
        "status_label": CANDIDATE_STATUS_LABELS[status],
        "comparable": True, "reason": None,
        "added": added, "removed": removed, "same_members": same_members,
        "counts": {
            "round1_candidates": len(round1_candidates),
            "fixed_point_candidates": len(fixed_point_candidates),
            "added": len(added), "removed": len(removed),
            "same_members": len(same_members),
            "same_members_evidence_changed": sum(
                1 for item in same_members if item["evidence_changed"]),
        },
    }


def not_comparable_candidates(round1_candidates, reason):
    return {
        "status": "not_comparable",
        "status_label": NOT_COMPARABLE_LABEL,
        "comparable": False, "reason": reason,
        "added": [], "removed": [], "same_members": [],
        "counts": {
            "round1_candidates": len(round1_candidates),
            "fixed_point_candidates": None,
            "added": 0, "removed": 0, "same_members": 0,
            "same_members_evidence_changed": 0,
        },
    }
