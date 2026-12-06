"""Summarize saved formal E5 runs and the person-attribute RCA comparison."""
import json
from pathlib import Path

from summarize_experiment_runs import frequency_input

ROOT = Path(__file__).resolve().parents[2]
ISSUE = ROOT / ".scratch" / "overlapping-community-detection"
FORMAL = ISSUE / "formal-runs"
ARTIFACTS = FORMAL / "attribute-diagnostic"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def concepts(record, key, exclusions):
    reasons = {tuple(sorted(row["people"])): row for row in exclusions}
    return [{
        "id": row["id"], "people": sorted(row["objects"]),
        "attributes": row["attributes"],
        "exclusion_reason": reasons.get(tuple(sorted(row["objects"])), {}).get(
            "exclusion_reason"),
    } for row in record["rca"][key]]


def formal_e5():
    manifest = read(FORMAL / "manifest-initial.json")
    summaries = []
    for case in manifest["cases"]:
        event_inputs = [(name, path, read(ISSUE / path)) for name, path in
                        zip(case["frequency_scenarios"], case["event_files"], strict=True)]
        for relative in case["records"]:
            record = read(ISSUE / relative)
            if record["config"]["mode"] != "E5":
                continue
            scenario, _ = frequency_input(record["config"], event_inputs)
            rca = record["rca"]
            people = sorted(rca["binary_relations"]["people"])
            expected = {(), tuple(people)}
            for name in ("initial_concepts", "scaled_concepts"):
                extents = {tuple(sorted(row["objects"])) for row in rca[name]}
                if extents != expected:
                    raise AssertionError(f"{record['id']} {name} extent mismatch")
            if rca["candidates"]:
                raise AssertionError(f"{record['id']} unexpectedly has RCA candidates")
            thresholds = [{
                "threshold": row["e4_threshold"],
                "candidate_count_before_distance": 0,
                "candidate_community_count": len(row["candidate_communities"]),
            } for row in record["results"]]
            if any(row["candidate_community_count"] for row in thresholds):
                raise AssertionError(f"{record['id']} has threshold candidates")
            summaries.append({
                "case": case["name"], "frequency_scenario": scenario,
                "people_count": len(people), "run_id": record["id"],
                "source_record": relative, "initial_concepts": concepts(
                    record, "initial_concepts", rca["excluded_concepts"]),
                "unpruned_recomputed_concepts": concepts(
                    record, "scaled_concepts", rca["excluded_concepts"]),
                "excluded_concepts": rca["excluded_concepts"],
                "candidate_count_before_distance": len(rca["candidates"]),
                "threshold_results": thresholds,
                "weight_version": record["config"]["weight_version"],
            })
    if len(summaries) != 6:
        raise AssertionError(f"expected six original E5 records, got {len(summaries)}")
    return summaries


def settings(record):
    config, basis = record["config"], record["input_basis"]
    return {key: config[key] for key in (
        "mode", "selected_types", "thresholds", "minimum_size", "distance_mode",
        "weight_version", "rca_rounds", "rca_minimum_size")} | {
        "candidate_rule": basis["candidate_rule"]}


def candidate_comparison(record):
    rca = record["rca"]
    initial = {tuple(sorted(row["objects"])): row["id"]
               for row in rca["initial_concepts"]}
    attributes = {row["id"]: row for row in rca["relation_attributes"]}
    population = set(rca["binary_relations"]["people"])
    comparison = []
    for candidate in rca["candidates"]:
        members = tuple(sorted(candidate["people"]))
        supporting = []
        for identifier in candidate["relation_attributes"]:
            attribute = attributes[identifier]
            extent = sorted(attribute["objects"])
            supporting.append({
                "id": identifier, "type": attribute["type"], "people": extent,
                "people_count": len(extent), "covers_all_people": set(extent) == population,
                "supporting_pairs": attribute["supporting_pairs"],
            })
        comparison.append({
            "people": list(members), "people_count": len(members),
            "present_in_initial_concept": members in initial,
            "matching_initial_concept_ids": [initial[members]] if members in initial else [],
            "relation_attributes": supporting,
        })
    return comparison


def case_summary(record, result_path, replay):
    rca = record["rca"]
    return {
        "run_id": record["id"], "result_file": result_path,
        "data_version": record["config"]["data_version"],
        "people": sorted(rca["binary_relations"]["people"]),
        "relationship_pairs": rca["binary_relations"]["pairs"],
        "settings": settings(record),
        "initial_concepts": concepts(record, "initial_concepts", rca["excluded_concepts"]),
        "unpruned_recomputed_concepts": concepts(
            record, "scaled_concepts", rca["excluded_concepts"]),
        "excluded_concepts": rca["excluded_concepts"],
        "candidate_count_before_distance": len(rca["candidates"]),
        "candidates": candidate_comparison(record),
        "e4_distance_matrices": [{
            "threshold": row["threshold"], "distance_matrix": row["distance_matrix"],
            "minimum_size": row["minimum_size"],
        } for row in record["e4_results"]],
        "threshold_candidate_counts": [{
            "threshold": row["e4_threshold"],
            "candidate_community_count": len(row["candidate_communities"]),
        } for row in record["results"]],
        "replay": replay,
    }


def markdown(formal, baseline, music, invariants, selected):
    lines = [
        "# E5 空結果與人物屬性診斷", "",
        "重跑：python .scratch/overlapping-community-detection/run_e5_attribute_diagnostic.py",
        "", "原正式 E5 六筆原始執行紀錄仍保存在 formal-runs/store/community-experiments/。",
        "", "## 正式 E5 空結果", "",
        "| 案例 | 頻率 | 人數 | 原始紀錄 | 初始／重算範圍 | 排除原因 | 門檻前候選 |",
        "| --- | --- | ---: | --- | --- | --- | ---: |",
    ]
    for row in formal:
        sizes = [len(c["people"]) for c in row["initial_concepts"]]
        reasons = "；".join(item["exclusion_reason"] for item in row["excluded_concepts"])
        source = "../" + row["source_record"].split("formal-runs/", 1)[1]
        lines.append(f"| {row['case']} | {row['frequency_scenario']} | {row['people_count']} "
                     f"| [{row['run_id']}]({source}) | {sizes} / {sizes} | {reasons} "
                     f"| {row['candidate_count_before_distance']} |")
    lines.extend([
        "", "## 18 人獨立對照", "",
        "輸入：[原始脈絡](inputs/assortative-base.ttl)、"
        "[新增音樂興趣](inputs/assortative-with-music.ttl)、"
        "[同群互動事件](inputs/assortative-events.json)。",
        "",
        f"兩份輸入使用同一組 {len(baseline['people'])} 個人物 URI、R1–R4 配對、"
        "事件、權重及分群設定。新增興趣的人物："
        + ", ".join(uri.rsplit("/", 1)[-1] for uri in selected) + ".",
        "", f"E4 距離矩陣一致：{invariants['e4_distance_matrices_equal']}；"
        f"R1–R4 配對一致：{invariants['relationship_pairs_equal']}；"
        f"兩次重播通過：{invariants['both_replays_passed']}。", "",
        f"原始脈絡候選數為 {baseline['candidate_count_before_distance']}；"
        f"新增興趣後為 {music['candidate_count_before_distance']}。", "",
        "| 候選人物集合 | 已在初始概念 | 關係屬性 | 屬性涵蓋人數 | 支持配對數 |",
        "| --- | --- | --- | ---: | ---: |",
    ])
    for candidate in music["candidates"]:
        people = ", ".join(uri.rsplit("/", 1)[-1] for uri in candidate["people"])
        for attr in candidate["relation_attributes"]:
            lines.append(f"| {people} | {candidate['present_in_initial_concept']} "
                         f"| {attr['type']} {attr['id']} | {attr['people_count']}/18 "
                         f"| {len(attr['supporting_pairs'])} |")
    lines.extend(["", "完整 URI、概念、候選來源、配對、矩陣與排除原因見 "
                  "[comparison.json](comparison.json)。",
                  "重跑後的原始 E5 結果見 "
                  "[baseline-e5-result.json](baseline-e5-result.json)、"
                  "[with-music-e5-result.json](with-music-e5-result.json)。",
                  ""])
    return "\n".join(lines)
