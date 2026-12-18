"""三類別第 1 輪快照的驗收檢查。"""
from three_context_rules import short


def _direction(result, direction_id):
    return next((row for row in result["selected_directions"]
                 if row["direction_id"] == direction_id), None)


def _extent_names(concept):
    return tuple(sorted(short(uri) for uri in concept["objects"]))


def _base_checks(result):
    checks = {
        "objects_recorded": (
            len(result["objects"]["people"]) == 5
            and len(result["objects"]["courses"]) == 3
            and len(result["objects"]["communities"]) == 3),
        "formal_contexts_recorded": set(result["formal_contexts"]) == {
            "people", "courses", "communities"},
        "initial_lattices_recorded": set(result["initial_lattices"]) == {
            "people", "courses", "communities"},
        "inference_source_recorded": bool(result.get("inference_source")),
        "selected_directions_recorded": bool(result["selected_directions"]),
        "pair_versions_recorded": bool(result["pair_versions"]),
        "all_selected_have_pair_version": all(
            row.get("pair_version") for row in result["selected_directions"]),
        "status_complete": result["status"] == "complete",
        "three_round1_lattices": set(result["round1"]["lattices"]) == {
            "people", "courses", "communities"},
        "three_round1_contexts": set(result["round1"]["contexts"]) == {
            "people", "courses", "communities"},
    }
    aliases = result["round1"]["aliases"]
    checks["aliases_read_round0_only"] = all(
        alias["read_round"] == 0
        and alias["target_lattice"]["round"] == 0
        and alias["input_lattice_version"]
        == result["initial_lattices"][alias["target_category"]]["version"]
        and alias["input_lattice_id"]
        == result["initial_lattices"][alias["target_category"]]["id"]
        for alias in aliases)
    checks["aliases_read_initial_concepts"] = all(
        any(concept["id"] == alias["target_concept"]["id"]
            and sorted(concept["objects"]) == alias["target_extent"]
            and list(concept["attributes"]) == alias["target_concept"]["intent"]
            for concept in result["initial_lattices"][alias["target_category"]]["concepts"])
        for alias in aliases)
    checks["alias_support_recorded_per_object"] = all(
        alias["objects"] == sorted(alias["supporting_pairs_by_object"])
        and all(alias["supporting_pairs_by_object"][obj]
                for obj in alias["objects"])
        for alias in aliases)
    for category, context in result["round1"]["contexts"].items():
        relational = context["relational_columns"]
        original = context["original_columns"]
        checks[f"{category}_columns_separate"] = not (set(original) & {
            column["column_id"] for column in relational})
        object_sets = [tuple(column["objects"]) for column in relational]
        checks[f"{category}_identical_columns_merged"] = (
            len(object_sets) == len(set(object_sets)))
        checks[f"{category}_lattice_reads_initial"] = (
            result["round1"]["lattices"][category]["input_lattice_version"]
            == result["initial_lattices"][category]["version"])
    return checks


def _sparse_checks(result):
    aliases = result["round1"]["aliases"]
    people_concepts = result["round1"]["lattices"]["people"]["concepts"]
    pq_concept = next(
        (concept for concept in people_concepts
         if _extent_names(concept) == ("P", "Q")), None)
    membership_alias = next((
        alias for alias in aliases
        if alias["relation_type"] == "membership"
        and alias["direction"] == "forward"
        and alias["source_category"] == "people"
        and alias["target_category"] == "communities"
        and tuple(short(uri) for uri in alias["target_extent"]) == ("X",)
        and tuple(short(uri) for uri in alias["objects"]) == ("P", "Q")), None)
    membership_pairs = (
        {short(obj): [[short(value) for value in pair]
                      for pair in pairs]
         for obj, pairs in membership_alias["supporting_pairs_by_object"].items()}
        if membership_alias else None)
    all_people_column = next((
        column for column in result["round1"]["contexts"]["people"]["relational_columns"]
        if len(column["objects"]) == 5), None)
    course_original_all = any(
        all(value == 1 for value in row)
        for index in range(len(result["round1"]["contexts"]["courses"]["original_columns"]))
        for row in [[row[index] for row in result["round1"]["contexts"]["courses"]["original_values"]]])
    course_relation_all = any(
        all(value == 1 for value in column["values"])
        for column in result["round1"]["contexts"]["courses"]["relational_columns"])
    excluded = result["excluded_concepts"]
    pq_excluded = next((row for row in excluded
                        if tuple(short(uri) for uri in row["extent"]) == ("P", "Q")), None)
    full_excluded = next((row for row in excluded
                          if tuple(short(uri) for uri in row["extent"])
                          == ("P", "Q", "R", "S", "T")), None)
    return {
        "pq_person_concept_exists": pq_concept is not None,
        "membership_x_alias_supports_pq": (
            membership_alias is not None
            and short(membership_alias["target_extent"][0]) == "X"
            and membership_pairs == {
                "P": [["P", "X"]], "Q": [["Q", "X"]]}
            and membership_alias["pair_version"]
            == result["pair_versions"]["membership"]["forward"]["version"]),
        "identical_columns_merged_across_relations": (
            all_people_column is not None
            and {alias["relation_type"] for alias in all_people_column["aliases"]}
            == {"enrollment", "membership"}),
        "course_original_and_relation_all_columns_separate": (
            course_original_all and course_relation_all),
        "round1_candidates_empty": result["candidates"] == [],
        "pq_excluded_below_minimum_size": (
            pq_excluded is not None
            and pq_excluded["exclusion_reason"] == "below_minimum_size"
            and bool(pq_excluded["relation_columns"])),
        "full_population_excluded": (
            full_excluded is not None
            and full_excluded["exclusion_reason"] == "covers_all_people"),
        "candidate_label_recorded": (
            result["candidate_label"] == "一輪對照候選"
            and result["round1"]["candidate_label"] == "一輪對照候選"),
    }


def _incomplete_checks(result):
    diagnostics = result["diagnostics"]
    directions = diagnostics["insufficient_directions"]
    reverse = next((row for row in directions
                    if row["direction_id"] == "membership:reverse"), None)
    return {
        "incomplete_status_label": (
            result["status"] == "input_incomplete"
            and result["status_label"] == "輸入不完整"
            and result["complete"] is False
            and result["input_complete"] is False),
        "stopped_scaling_and_candidates": (
            result["scaling_completed"] is False
            and result["candidate_selection_completed"] is False
            and result["round1"] is None
            and result["candidates"] == []
            and result["excluded_concepts"] == []),
        "incomplete_reason_recorded": (
            "輸入不完整" in (result["reason"] or "")
            and "停止候選產生" in (result["reason"] or "")
            and diagnostics["affected_directions"] == ["membership:reverse"]),
        "reverse_direction_diagnostic_recorded": (
            reverse is not None
            and reverse["unknown_pair_count"] == len(reverse["unknown_pairs"])
            and reverse["unknown_pair_count"] > 0
            and bool(reverse["reason"])),
        "inputs_and_selected_directions_kept": (
            bool(result["objects"]) and bool(result["formal_contexts"])
            and bool(result["initial_lattices"])
            and _direction(result, "membership:reverse") is not None),
    }


def _membership_off_checks(result):
    return {
        "no_membership_aliases": all(
            alias["relation_type"] != "membership"
            for alias in result["round1"]["aliases"]),
        "no_membership_pair_version": "membership" not in result["pair_versions"],
        "pq_concept_absent": all(
            _extent_names(concept) != ("P", "Q")
            for concept in result["round1"]["lattices"]["people"]["concepts"]),
        "no_candidates": result["candidates"] == [],
    }


def acceptance_checks(cases):
    sparse = cases["threeContextSparse"]["result"]
    dense = cases["threeContextDense"]["result"]
    incomplete = cases["threeContextIncomplete"]["result"]
    no_membership = cases["threeContextMembershipOff"]["result"]
    checks = {}
    checks.update({f"sparse_{key}": value
                   for key, value in _base_checks(sparse).items()})
    checks.update(_sparse_checks(sparse))
    checks["dense_equals_sparse"] = dense == sparse
    checks["dense_selected_new_directions_own_handoff"] = all(
        _direction(dense, direction_id) is not None
        for direction_id in ("enrollment:reverse", "membership:reverse"))
    checks.update({f"incomplete_{key}": value
                   for key, value in _incomplete_checks(incomplete).items()})
    checks.update({f"membership_off_{key}": value
                   for key, value in _membership_off_checks(no_membership).items()})
    return {"checks": checks, "passed": all(checks.values())}
