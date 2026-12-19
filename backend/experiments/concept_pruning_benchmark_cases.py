"""Section 7 較大合成計時輸入的候選設定、門檻與挑選條件。"""
from app.generation.config import CountRange, GenerationConfig

DATASET_ID = "aprioriPruningBenchmark"
BENCHMARK_SCRIPT = "backend/experiments/run_apriori_pruning_benchmark.py"
SELECTION_VERSION = 1
MINIMUM_SIZE = 3
DISTANCE_THRESHOLD = 0.5
SELECTED_TYPES = ["R1", "R2", "R3", "R4"]
OBSERVATION_PERIOD = ("2026-01-01", "2026-01-31")

ATTRIBUTES = {
    "person_interests": {"minimum": 1, "maximum": 1},
    "person_expertise": {"minimum": 1, "maximum": 1},
    "course_fields": {"minimum": 1, "maximum": 2},
    "course_methods": {"minimum": 1, "maximum": 2},
    "community_themes": {"minimum": 1, "maximum": 2},
    "community_activities": {"minimum": 1, "maximum": 2},
}

CANDIDATE_SPECS = (
    {
        "key": "benchmarkEightFour", "label": "8 人、4 課程、3 社團（seed 40）",
        "students": 6, "teachers": 3, "overlapping_people": 1,
        "courses": 4, "communities": 3, "seed": 40,
    },
    {
        "key": "benchmarkEightFive", "label": "8 人、5 課程、3 社團（seed 8）",
        "students": 6, "teachers": 3, "overlapping_people": 1,
        "courses": 5, "communities": 3, "seed": 8,
    },
    {
        "key": "benchmarkNineFour", "label": "9 人、4 課程、3 社團（seed 54）",
        "students": 7, "teachers": 3, "overlapping_people": 1,
        "courses": 4, "communities": 3, "seed": 54,
    },
)

CRITERIA = {
    "minimum_people_exclusive": 6,
    "requires_larger_than_six_people": True,
    "requires_prunable_branches": True,
    "requires_nonempty_candidates": True,
    "minimum_pruned_branches": 1,
    "minimum_candidates": 1,
    "ranking": ["matrix_cells", "retained_concepts", "pruned_branches"],
    "ranking_order": "descending",
    "minimum_support_rule": "minimum_size",
    "minimum_size": MINIMUM_SIZE,
    "distance_threshold": DISTANCE_THRESHOLD,
    "selected_types": list(SELECTED_TYPES),
    "scaling_rule": "one_round_existential",
    "rca_rounds": 1,
    "data_version_rule": "sha256_of_archived_turtle_bytes",
    "selection_completed_before_baseline": True,
}


def attribute_mapping(spec=None):
    return {
        key: {"minimum": value["minimum"], "maximum": value["maximum"]}
        for key, value in ((spec or {}).get("attributes") or ATTRIBUTES).items()
    }


def generation_config(spec):
    return GenerationConfig(
        students=spec["students"], teachers=spec["teachers"],
        overlapping_people=spec["overlapping_people"],
        courses=spec["courses"], communities=spec["communities"],
        seed=spec["seed"],
        attributes={
            key: CountRange(**value)
            for key, value in attribute_mapping(spec).items()
        })


def build_selection_payload(run_id, created_at, evaluated):
    entries = [item["entry"] for item in evaluated]
    ranking = CRITERIA["ranking"]
    eligible = [entry for entry in entries if entry["eligible"]]
    if not eligible:
        raise ValueError("沒有符合條件的較大合成計時輸入。")
    ranked = sorted(
        eligible,
        key=lambda entry: tuple(entry["metrics"][field] for field in ranking),
        reverse=True)
    for rank, entry in enumerate(ranked, start=1):
        entry["rank"] = rank
        entry["ranked_before_baseline"] = True
    for entry in entries:
        entry.setdefault("rank", None)
        entry.setdefault("ranked_before_baseline", False)
    selected = ranked[0]
    return {
        "selection_version": SELECTION_VERSION,
        "run_id": run_id, "created_at": created_at,
        "script": BENCHMARK_SCRIPT, "criteria": CRITERIA,
        "candidates": entries, "selected": selected,
        "selected_key": selected["key"],
        "selected_data_version": selected["data_version"],
        "selected_before_timing": True, "timing_started": False,
    }
