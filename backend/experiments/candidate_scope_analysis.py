"""依範圍拆分正式 E5 候選，並比較共用輸入的基準組與研究組。"""
from app.relationship_analysis.candidate_experiments import _candidate_result

NARROWED_REASON = "relation_attributes_not_narrowed"
NARROWED_LABEL = "關係屬性未縮小範圍"


def short(uri):
    return uri.rsplit("/", 1)[-1]


def people_key(people):
    return tuple(sorted(short(person) for person in people))


def candidate_source(candidate):
    return {
        "candidate_id": candidate.get("concept_id"),
        "initial_concepts": list(candidate.get("initial_concepts", [])),
        "relation_attributes": list(candidate.get("relation_attributes", [])),
        "supporting_pairs": candidate.get("supporting_pairs", []),
    }


def candidate_summary(candidate):
    return {
        "concept_id": candidate.get("concept_id"),
        "people": list(candidate.get("people", [])),
        "eligible": candidate.get("eligible", True),
        "relation_attributes_narrowed": candidate.get("relation_attributes_narrowed"),
        "original_attribute_people": list(candidate.get("original_attribute_people", [])),
        "full_intent_people": list(candidate.get("full_intent_people",
                                                candidate.get("extent", []))),
        "initial_concepts": list(candidate.get("initial_concepts", [])),
        "relation_attributes": list(candidate.get("relation_attributes", [])),
        "supporting_pairs": candidate.get("supporting_pairs", []),
        "source": candidate_source(candidate),
    }


def is_narrowed(candidate):
    original = candidate.get("original_attribute_people")
    full = candidate.get("full_intent_people", candidate.get("extent"))
    computed = (set(full) < set(original)) if original is not None and full is not None else None
    flag = candidate.get("relation_attributes_narrowed")
    if computed is not None:
        if isinstance(flag, bool) and flag != computed:
            raise ValueError(f"候選 {candidate.get('concept_id')} 的縮小標記與範圍欄位不一致。")
        return computed
    return bool(flag)


def split_candidates(candidates):
    baseline = list(candidates)
    study, excluded = [], []
    for candidate in baseline:
        if is_narrowed(candidate):
            study.append(candidate)
        else:
            excluded.append({
                **candidate_summary(candidate),
                "exclusion_reason": NARROWED_REASON,
                "exclusion_label": NARROWED_LABEL,
            })
    return baseline, study, excluded


def _members(communities):
    return sorted(tuple(group["people"]) for group in communities)


def compare_results(baseline_results, study_results, excluded):
    differences = []
    for baseline, study in zip(baseline_results, study_results, strict=True):
        baseline_by = {tuple(group["people"]): group for group in baseline["communities"]}
        study_by = {tuple(group["people"]): group for group in study["communities"]}
        retained, source_changes = [], []
        for members in sorted(baseline_by.keys() & study_by.keys()):
            base_sources = baseline_by[members]["candidate_sources"]
            study_sources = study_by[members]["candidate_sources"]
            same_sources = base_sources == study_sources
            retained.append({
                "people": list(members), "same_sources": same_sources,
                "baseline_sources": base_sources, "study_sources": study_sources,
            })
            if not same_sources:
                source_changes.append(retained[-1])
        differences.append({
            "threshold": baseline.get("e4_threshold", baseline.get("threshold")),
            "same_communities": _members(baseline["communities"]) == _members(study["communities"]),
            "same_overlapping_members": (sorted(baseline["overlapping_members"])
                                          == sorted(study["overlapping_members"])),
            "removed_communities": [baseline_by[key] for key in sorted(baseline_by.keys() - study_by.keys())],
            "added_communities": [study_by[key] for key in sorted(study_by.keys() - baseline_by.keys())],
            "retained_communities": retained,
            "source_changes": source_changes,
        })
    return {
        "threshold_results": differences,
        "candidate_source_changes": [{
            "concept_id": row["concept_id"], "people": row["people"],
            "change": "removed_from_study", "reason": row["exclusion_reason"],
            "source": row["source"],
        } for row in excluded],
    }


def _clustering_inputs(e4_results):
    return {
        "distance_matrices": [{
            "threshold": row["threshold"], "minimum_size": row["minimum_size"],
            "distance_matrix": row["distance_matrix"],
        } for row in e4_results],
        "settings": [{
            "threshold": row["threshold"], "minimum_size": row["minimum_size"],
            "selected_types": row.get("selected_types"),
            "distance_mode": row.get("distance_mode"),
            "weight_profile": row.get("weight_profile"),
        } for row in e4_results],
    }


def build_case_result(spec, original, validation, inputs, records,
                      baseline_consistent, regression):
    baseline, study, excluded = split_candidates(original["rca"]["candidates"])
    study_results = [_candidate_result(e4, study, rca=original["rca"])
                     for e4 in original["e4_results"]]
    baseline_inputs = _clustering_inputs(original["e4_results"])
    study_inputs = _clustering_inputs(original["e4_results"])
    same_matrix = (baseline_inputs["distance_matrices"]
                   == study_inputs["distance_matrices"])
    same_settings = baseline_inputs["settings"] == study_inputs["settings"]
    config, basis = original["config"], original["input_basis"]
    return {
        "case": spec["key"], "dataset_id": spec["identifier"],
        "inputs": inputs, "data_version": validation["version"],
        "validation": {"id": validation["id"], "passed": validation["passed"],
                       "version": validation["version"]},
        "initial_lattice_id": original["rca"]["initial_lattice_id"],
        "records": records,
        "settings": {
            "config": config, "candidate_rule": basis.get("candidate_rule"),
            "scaling_rule": basis.get("scaling_rule"), "rca_rounds": basis.get("rca_rounds"),
            "initial_lattice_id": basis.get("initial_lattice_id"),
            "initial_lattice_version": basis.get("initial_lattice_version"),
            "pair_version": basis.get("pair_version"),
            "weights": original["e4_results"][0]["weight_profile"]["weights"],
        },
        "shared": {
            "e5_run_id": original["id"], "e4_run_id": original.get("e4_run_id"),
            "selected_types": config["selected_types"],
            "thresholds": config["thresholds"], "minimum_size": config["minimum_size"],
            "distance_matrices": baseline_inputs["distance_matrices"],
            "clustering_settings": baseline_inputs["settings"],
            "same_distance_matrix": same_matrix,
            "same_clustering_settings": same_settings,
            "baseline_results_match_formal_e5": baseline_consistent,
            "study_uses_same_distance_matrices": same_matrix,
        },
        "input_candidates": {"baseline": [candidate_summary(c) for c in baseline],
                             "study": [candidate_summary(c) for c in study],
                             "study_excluded": excluded},
        "baseline_group": {"candidate_count": len(baseline),
                           "candidate_ids": [c["concept_id"] for c in baseline],
                           "clustering_inputs": baseline_inputs,
                           "results": original["results"]},
        "study_group": {"candidate_count": len(study),
                        "candidate_ids": [c["concept_id"] for c in study],
                        "clustering_inputs": study_inputs,
                        "results": study_results},
        "differences": compare_results(original["results"], study_results, excluded),
        "formal_e5_regression": regression,
    }
