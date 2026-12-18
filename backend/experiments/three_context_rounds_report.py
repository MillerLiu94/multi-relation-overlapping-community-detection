"""三類別多輪收斂、別名歷程、固定點候選與輪數上限的驗收檢查。"""
from three_context_rules import short
from three_context_rounds_checks import (
    all_round_checks, columns_sig, has_extent, lattices_sig, names_tuple,
)
from three_context_case_specs import (
    FIXED_POINT_CASE, LIMIT_FOUR_CASE, MEMBERSHIP_OFF_ROUNDS_CASE,
)
from three_context_comparison_report import comparison_acceptance_checks
from three_context_rounds_evidence import (
    alias_pairs, candidate_member_pairs,
)


def _fixed_point_checks(result):
    checks = {}
    people = result["objects"]["people"]
    checks["three_fixed_point_round_five"] = (
        result["status"] == "fixed_point"
        and result["fixed_point_reached"] is True
        and result["fixed_point_round"] == 5
        and result["rounds_executed"] == 5
        and result["max_rounds"] == 5)
    rounds = result["rounds"]
    checks["round1_empty_candidates_retained"] = (
        result["round1"]["round"] == 1
        and result["round1"]["candidates"] == []
        and result["round1"]["candidate_label"] == "一輪對照候選"
        and result["round1_candidates"] == [])
    checks["round2_courses_ab"] = has_extent(
        rounds[1]["lattices"]["courses"], ("A", "B"))
    checks["round3_people_pqr"] = has_extent(
        rounds[2]["lattices"]["people"], ("P", "Q", "R"))
    checks["round4_communities_xy"] = has_extent(
        rounds[3]["lattices"]["communities"], ("X", "Y"))
    checks["round4_changed_round5_fixed"] = (
        rounds[3]["fixed_point_detected"] is False
        and rounds[4]["fixed_point_detected"] is True
        and bool(rounds[4]["new_aliases"]))
    stop_alias = next((
        alias for alias in rounds[4]["new_aliases"]
        if alias["relation_type"] == "membership"
        and alias["direction"] == "forward"
        and names_tuple(alias["target_extent"]) == ("X", "Y")
        and names_tuple(alias["objects"]) == ("P", "Q", "R")), None)
    checks["round5_new_membership_alias_saved"] = (
        stop_alias is not None
        and alias_pairs(stop_alias) == {
            "P": [("P", "X")], "Q": [("Q", "X")], "R": [("R", "Y")]}
        and any(alias["alias_id"] == stop_alias["alias_id"]
                for alias in result["fixed_point"]["new_aliases"])
        and len(result["fixed_point"]["new_aliases"]) >= 1)
    context = rounds[1]["contexts"]["communities"]
    objects = result["objects"]["communities"]
    x_flags = [int(short(obj) == "X") for obj in objects]
    original_x = any(
        [row[index] for row in context["original_values"]] == x_flags
        for index in range(len(context["original_columns"])))
    relational_x = any(
        names_tuple(column["objects"]) == ("X",)
        for column in context["relational_columns"])
    checks["round2_communities_x_original_and_relation_separate"] = (
        original_x and relational_x
        and not (set(context["original_columns"]) & {
            column["column_id"]
            for column in context["relational_columns"]}))
    first = next((
        alias for alias in rounds[0]["aliases"]
        if alias["relation_type"] == "membership"
        and alias["direction"] == "forward"
        and names_tuple(alias["target_extent"]) == ("X",)), None)
    second = next((
        alias for alias in rounds[1]["aliases"]
        if first and alias["alias_id"] == first["alias_id"]), None)
    checks["same_extent_changed_intent_locates_round_concept"] = (
        first is not None and second is not None
        and first["target_concept"]["intent"] != second["target_concept"]["intent"]
        and first["input_lattice_version"]
        != second["input_lattice_version"]
        and second["target_concept"]["id"] in {
            concept["id"]
            for concept in rounds[0]["lattices"]["communities"]["concepts"]}
        and second["input_lattice_version"]
        == rounds[0]["lattices"]["communities"]["version"]
        and [item["round"] for item in second["readings"]] == [1, 2])
    candidates = result["fixed_point"]["candidates"]
    candidate = candidates[0] if len(candidates) == 1 else None
    checks["fixed_point_unique_candidate_pqr"] = (
        candidate is not None
        and names_tuple(candidate["extent"]) == ("P", "Q", "R")
        and candidate["candidate_label"] == "固定點候選"
        and candidate["fixed_point_candidate"] is True
        and names_tuple(candidate["people"]) == ("P", "Q", "R"))
    pair_map = ({member: set(pairs) for member, pairs in
                 candidate_member_pairs(candidate).items()} if candidate else {})
    required = {
        "P": {("P", "A"), ("P", "X")},
        "Q": {("Q", "B"), ("Q", "X")},
        "R": {("R", "B"), ("R", "Y")},
    }
    checks["members_retrieve_course_and_club_support_pairs"] = all(
        required[member] <= pair_map.get(member, set()) for member in required)
    fixed = result["fixed_point"]
    checks["fixed_point_complete_lattices_and_exclusions"] = (
        set(fixed["lattices"]) == {"people", "courses", "communities"}
        and bool(fixed["excluded_concepts"])
        and bool(fixed["concept_diagnostics"])
        and any(row["exclusion_reason"] == "covers_all_people"
                for row in fixed["excluded_concepts"])
        and all(set(candidate["extent"]) <= set(people)
                for candidate in candidates))
    return checks


def rounds_acceptance_checks(cases, two_category_probe=None):
    checks = {}
    two = cases["twoCategoryConvergence"]["result"]
    rounds = two["rounds"]
    checks["two_category_fixed_point_round_four"] = (
        two["status"] == "fixed_point" and two["fixed_point_round"] == 4
        and two["rounds_executed"] == 4 and two["max_rounds"] == 4
        and rounds[3]["comparison_with_previous"]
        == {"same_lattices": True, "same_relational_columns": True}
        and columns_sig(rounds[2]) == columns_sig(rounds[3])
        and lattices_sig(rounds[2]) == lattices_sig(rounds[3])
        and bool(rounds[3]["new_aliases"])
        and all(alias["first_round"] == 4
                for alias in rounds[3]["new_aliases"]))
    probe = two_category_probe["rounds"] if two_category_probe else []
    checks["two_category_fifth_probe_same_columns_and_lattices"] = (
        len(probe) >= 5 and probe[4]["round"] == 5
        and columns_sig(probe[3]) == columns_sig(probe[4])
        and lattices_sig(probe[3]) == lattices_sig(probe[4]))
    checks.update(_fixed_point_checks(cases[FIXED_POINT_CASE]["result"]))
    limit = cases[LIMIT_FOUR_CASE]["result"]
    checks["limit_four_not_converged"] = (
        limit["status"] == "limit_reached"
        and limit["status_label"] == "未達固定點"
        and limit["max_rounds"] == 4 and limit["rounds_executed"] == 4
        and len(limit["rounds"]) == 4
        and limit["fixed_point"]["reached"] is False
        and limit["fixed_point"]["round"] is None
        and limit["fixed_point"]["candidates"] == []
        and limit["candidates"] == []
        and limit["round1"]["candidates"] == []
        and limit["rounds"][3]["fixed_point_detected"] is False)
    off = cases[MEMBERSHIP_OFF_ROUNDS_CASE]["result"]
    checks["membership_off_no_qualified_candidates"] = (
        off["status"] == "fixed_point"
        and off["fixed_point_reached"] is True
        and off["candidates"] == []
        and off["fixed_point"]["candidates"] == []
        and off["round1"]["candidates"] == []
        and all(alias["relation_type"] != "membership"
                for record in off["rounds"]
                for alias in record["aliases"]))
    checks.update(all_round_checks(cases))
    checks.update(comparison_acceptance_checks(cases)["checks"])
    return {"checks": checks, "passed": all(checks.values())}
