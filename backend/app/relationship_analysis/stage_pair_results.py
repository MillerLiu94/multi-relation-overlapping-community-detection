"""Project saved inference-stage facts into pair states and established pairs."""
from itertools import combinations_with_replacement

from .catalog import RELATION_TYPES
from .distance import reciprocal_weighted_distance
from .rca_input import issue_affects_type


def relation_state(relation, coverage, issue):
    fact_state = relation["fact_status"]
    if relation["counted"]:
        status, reason = "established", None
    elif fact_state == "acquired":
        status, reason = "unknown", "已有關係事實未通過證據驗證。"
    elif coverage != "complete":
        status, reason = "unknown", f"關係涵蓋狀態為 {coverage}；未列配對不可判為不成立。"
    elif issue is not None:
        status, reason = "unknown", issue["message"]
    else:
        status, reason = "not_established", None
    evidence = {"facts": relation["facts"], "supporting_facts": relation["supporting_facts"]}
    return {"fact_status": fact_state, "coverage_status": coverage, "status": status,
            "weight": relation["weight"], "evidence": evidence, "reason": reason}


def stage_pairs(people, rows, coverage, issues, weights):
    by_pair = {tuple(row["people"]): row for row in rows}
    first_issue = {kind: next((item for item in issues if issue_affects_type(item, kind)), None)
                   for kind in RELATION_TYPES}
    results, missing = [], []
    binary_pairs = {kind: [] for kind in RELATION_TYPES}
    for pair in combinations_with_replacement(people, 2):
        facts = by_pair.get(pair, {})
        relations = {kind: relation_state(
            facts.get("relationships", {}).get(kind, {
                "fact_status": "not_acquired", "counted": False, "weight": 0,
                "facts": [], "supporting_facts": [],
            }), coverage[kind], first_issue[kind]) for kind in RELATION_TYPES}
        if pair[0] == pair[1]:
            status, distance = "self", 0
        else:
            unknown = [kind for kind, row in relations.items() if row["status"] == "unknown"]
            established = [kind for kind, row in relations.items() if row["status"] == "established"]
            for kind in established:
                binary_pairs[kind].append(list(pair))
            if unknown:
                status, distance = "insufficient_data", None
                missing.extend({"people": list(pair), "type": kind,
                                "reason": relations[kind]["reason"]} for kind in unknown)
            elif not established:
                status, distance = "no_direct_relationship", "infinity"
            else:
                status = "calculated"
                distance = reciprocal_weighted_distance([(weights[kind], 1) for kind in established])
        results.append({"people": list(pair), "status": status, "distance": distance,
                        "relationships": relations})
    return results, missing, binary_pairs
