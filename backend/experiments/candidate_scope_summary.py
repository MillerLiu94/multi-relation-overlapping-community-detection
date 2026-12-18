"""輸出候選範圍對照單次執行的會議摘要。"""
from candidate_scope_analysis import short

CASE_TITLES = {"fivePerson": "五人案例", "sixPerson": "六人案例"}


def _names(uris):
    return "／".join(short(uri) for uri in uris) if uris else "（空）"


def _flag(value):
    return str(value).lower()


def _source_text(source):
    return (f"候選 `{source.get('candidate_id')}`；初始概念 {source.get('initial_concepts')}；"
            f"關係屬性 {source.get('relation_attributes')}；"
            f"支持配對 {len(source.get('supporting_pairs', []))} 筆")


def _communities(communities):
    if not communities:
        return "（空）"
    parts = []
    for group in communities:
        sources = ", ".join(str(source["candidate_id"]) for source in group["candidate_sources"])
        parts.append(f"{_names(group['people'])}（來源 {sources}）")
    return "；".join(parts)


def _case_lines(key, case):
    title = CASE_TITLES.get(key, key)
    inputs = case["inputs"]
    lines = [
        f"## {title}：候選範圍對照", "",
        f"- 輸入：[{inputs['turtle']['path']}]({inputs['turtle']['path']})"
        f"（sha256 `{inputs['turtle']['sha256']}`）、"
        f"[{inputs['metadata']['path']}]({inputs['metadata']['path']})；"
        f"資料版本 `{case['data_version']}`。",
        f"- 正式 E5 紀錄：`{case['records']['original_record']}`；"
        f"重跑紀錄：`{case['records']['replay_record']}`；"
        f"初始概念格：`{case['initial_lattice_id']}`。", "",
        "### 候選與研究組排除", "",
        "| 候選人物 | 關係屬性縮小範圍 | 研究組 | 排除原因 |",
        "| --- | --- | --- | --- |",
    ]
    excluded_by_id = {row["concept_id"]: row for row in case["input_candidates"]["study_excluded"]}
    study_ids = set(case["study_group"]["candidate_ids"])
    for row in case["input_candidates"]["baseline"]:
        kept = row["concept_id"] in study_ids
        reason = "—" if kept else excluded_by_id[row["concept_id"]]["exclusion_reason"]
        lines.append(f"| {_names(row['people'])} | "
                     f"{_flag(row['relation_attributes_narrowed'])} | "
                     f"{'保留' if kept else '排除'} | {reason} |")
    lines.extend(["", "### 最終人物社群與重疊成員", ""])
    for baseline, study, diff in zip(case["baseline_group"]["results"],
                                     case["study_group"]["results"],
                                     case["differences"]["threshold_results"], strict=True):
        lines.extend([
            f"門檻 `{diff['threshold']}`、最小群規模 `{case['shared']['minimum_size']}`"
            "（兩組共用同一份距離矩陣）：",
            f"- 基準組社群：{_communities(baseline['communities'])}；"
            f"重疊成員：{_names(baseline['overlapping_members'])}。",
            f"- 研究組社群：{_communities(study['communities'])}；"
            f"重疊成員：{_names(study['overlapping_members'])}。",
            f"- 社群相同：{_flag(diff['same_communities'])}；"
            f"重疊成員相同：{_flag(diff['same_overlapping_members'])}。",
        ])
        if diff["removed_communities"]:
            removed = "；".join(
                f"{_names(group['people'])}（來源 "
                f"{', '.join(str(source['candidate_id']) for source in group['candidate_sources'])}）"
                for group in diff["removed_communities"])
            lines.append(f"- 基準組移除的社群：{removed}。")
        if diff["source_changes"]:
            changed = "；".join(_names(row["people"]) for row in diff["source_changes"])
            lines.append(f"- 保留社群但候選來源改變：{changed}。")
    changes = case["differences"]["candidate_source_changes"]
    if changes:
        lines.append("- 移除候選的來源差異：" + "；".join(
            f"{_names(row['people'])}：{_source_text(row['source'])}" for row in changes) + "。")
    regression = case["formal_e5_regression"]
    lines.extend([
        "", "### 正式 E5 回歸", "",
        f"建立、查回及重跑檢查：{'通過' if regression['passed'] else '未通過'}"
        f"（建立 `{regression['created']}`、"
        f"查回相同 `{regression['fetched_equals_created']}`、"
        f"重跑結果相同 `{regression['replay_results_equal']}`）。",
    ])
    for row in regression["expected_candidates"]:
        lines.append(
            f"- {_names(row['people'])}：eligible={_flag(row['eligible'])}，"
            f"relation_attributes_narrowed={_flag(row['relation_attributes_narrowed'])}，"
            f"來源欄位完整={_flag(row['source_present'])}。")
    return lines


def meeting_summary(result):
    rules = result["rules"]
    lines = [
        "# RCA 候選範圍對照與正式 E5 回歸", "",
        f"重跑：`python {result['script']}`", "",
        f"執行識別：`{result['run_id']}`；建立時間：`{result['created_at']}`；"
        f"整體驗收：{'通過' if result['acceptance']['passed'] else '未通過'}。", "",
        "完整設定見 [settings.json](settings.json)，可機讀結果見 [result.json](result.json)，"
        "執行清單見 [manifest.json](manifest.json)。", "",
        "## 對照規則", "",
        f"- 基準組：{rules['baseline_group']}。",
        f"- 研究組：{rules['study_group']}。",
        f"- 範圍診斷：{rules['scope_diagnostic']}。",
        f"- 分群：{rules['clustering']}。", "",
    ]
    for key, case in result["cases"].items():
        lines.extend(_case_lines(key, case))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
