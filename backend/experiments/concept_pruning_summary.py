"""輸出六人未剪枝基準單次執行的會議摘要。"""
from concept_pruning_identities import short


def _names(uris):
    return "／".join(short(uri) for uri in uris) if uris else "（空集合）"


def _attributes(items):
    return "、".join(f"`{item}`" for item in items) if items else "（無）"


def _flag(value):
    return "是" if value else "否"


def _optional(value):
    return "（無）" if value is None else value


def _source_text(source, candidates_by_id):
    candidate = candidates_by_id.get(source.get("candidate_id"))
    label = _names(candidate["people"]) if candidate else f"候選 {source.get('candidate_id')}"
    return (
        f"{label}（候選 {source.get('candidate_id')}；初始概念 "
        f"{source.get('initial_concepts')}；關係屬性 "
        f"{source.get('relation_attributes')}；支持配對 "
        f"{len(source.get('supporting_pairs', []))} 筆）")


def _checks_text(checks):
    failed = [key for key, value in checks.items() if not value]
    if failed:
        return f"未通過（{'、'.join(failed)}）"
    return f"全部通過（{len(checks)} 項）"


def _context_lines(result):
    source = result["source"]
    baseline = result["formal_e5_baseline"]
    settings = result["settings"]
    distance = result["distance_settings"]
    context = result["context"]
    summary = result["context_summary"]
    environment = result["environment"]
    return [
        "## 封存脈絡", "",
        f"- 脈絡檔：[context.json]({context['path']})"
        f"（sha256 `{context['sha256']}`）；建立命令：`{result['command']}`。",
        f"- 資料集 `{source.get('dataset_id')}`；資料版本 `{source.get('data_version')}`；"
        f"輸入來源 `{source.get('input_source')}`；推理來源階段 "
        f"`{_optional(source.get('source_stage'))}`（無表示原始快照分析）；推理工作 "
        f"`{_optional(source.get('inference_job_id'))}`。",
        f"- 配對版本 `{source.get('pair_version')}`；初始概念格 "
        f"`{(source.get('initial_lattice') or {}).get('id')}`"
        f"（版本 `{(source.get('initial_lattice') or {}).get('version')}`，"
        f"{(source.get('initial_lattice') or {}).get('concept_count')} 個概念）；"
        f"縮放規則 `{source.get('scaling_rule')}`。",
        f"- 正式 E5 基準：執行 `{baseline.get('formal_e5_run_id')}`"
        f"（E4 執行 `{baseline.get('e4_run_id')}`；候選範圍對照執行 "
        f"`{baseline.get('candidate_scope_run_id')}`）；紀錄 "
        f"[{baseline['record']['path']}]({baseline['record']['path']})"
        f"（sha256 `{baseline['record']['sha256']}`）。",
        f"- 封存矩陣：{summary['matrix_people']} 位人物 × "
        f"{summary['matrix_columns']} 欄（原有屬性 "
        f"{summary['original_attribute_count']} 欄、關係屬性 "
        f"{summary['relation_attribute_count']} 欄）；距離矩陣 "
        f"{summary['distance_people']} 人 × {summary['distance_matrix_size']} 人。",
        f"- 距離矩陣人物順序：{_names(distance.get('people', []))}；"
        f"距離門檻 `{distance.get('threshold')}`；最小群規模 "
        f"`{distance.get('minimum_size')}`；距離模式 "
        f"`{distance.get('distance_mode')}`；權重 `{distance.get('weights')}`。",
        f"- 分群演算法版本 `{distance.get('algorithm_version')}`；候選內分群版本 "
        f"`{distance.get('candidate_clustering_version')}`；分群規則 "
        f"`{distance.get('candidate_clustering_rule')}`。",
        f"- 列舉器版本 `{settings.get('enumerator_version')}`；支持度門檻 "
        f"`{settings.get('support_threshold')}`；剪枝啟用："
        f"{_flag((settings.get('pruning') or {}).get('enabled'))}；剪枝位置 "
        f"`{(settings.get('pruning') or {}).get('position')}`。",
        f"- 執行環境：Python {environment.get('python_version')}"
        f"（{environment.get('python_implementation')}）、"
        f"{environment.get('platform')}。",
        "",
    ]


def _concept_lines(result):
    lines = ["## 完整未剪枝概念列舉", ""]
    for concept in result["enumeration"]["concepts"]:
        lines.append(
            f"- 概念 {concept['id']}：外延 {_names(concept['extent'])}；"
            f"支持度 {len(concept['extent'])}；意涵 "
            f"{_attributes(concept['intent'])}。")
    lines.append("")
    return lines


def _clustering_lines(result):
    candidates = result["candidate_selection"]["candidates"]
    by_id = {row["concept_id"]: row for row in candidates}
    clustering = result["clustering_result"]
    lines = ["## 候選與候選內分群", ""]
    for candidate in candidates:
        lines.append(
            f"- 候選 {candidate['concept_id']}：人物 {_names(candidate['people'])}；"
            f"關係屬性 {candidate['relation_attributes']}；初始概念 "
            f"{candidate['initial_concepts']}；支持配對 "
            f"{len(candidate['supporting_pairs'])} 筆；關係屬性縮小範圍："
            f"{_flag(candidate.get('relation_attributes_narrowed'))}。")
    for group in clustering["communities"]:
        sources = "；".join(
            _source_text(source, by_id)
            for source in group.get("candidate_sources", []))
        lines.append(f"- 最終人物社群 {_names(group['people'])}；候選來源：{sources}。")
    lines.append(f"- 重疊成員：{_names(clustering['overlapping_members'])}。")
    lines.append("")
    return lines


def _comparison_lines(result):
    lines = ["## 正式 E5 核對與驗收", ""]
    comparison = result.get("formal_e5_comparison")
    if comparison is not None:
        lines.append(
            f"- 正式 E5 基準未剪枝：{_flag(comparison.get('formal_e5_is_unpruned'))}；"
            f"比對檢查：{_checks_text(comparison.get('checks') or {})}。")
    rerun = result.get("rerun_comparison")
    if rerun is not None:
        lines.append(
            f"- 封存脈絡重跑比對（來源 `{rerun.get('source_run_id')}`）："
            f"{_checks_text(rerun.get('checks') or {})}。")
    acceptance = result["acceptance"]
    lines.append(
        f"- 整體驗收：{'通過' if acceptance['passed'] else '未通過'}；"
        f"{_checks_text(acceptance['checks'])}。")
    lines.append(f"- 另存重跑命令：`{result['rerun_command']}`。")
    return lines


def meeting_summary(result):
    lines = [
        "# 一輪 RCA 縮放後 Apriori 剪枝：六人未剪枝基準", "",
        f"重跑封存脈絡：`{result['rerun_command']}`", "",
        f"執行識別：`{result['run_id']}`；建立時間：`{result['created_at']}`；"
        f"整體驗收：{'通過' if result['acceptance']['passed'] else '未通過'}。", "",
        "完整設定見 [settings.json](settings.json)，可機讀結果見 "
        "[result.json](result.json)，封存脈絡見 [context.json](context.json)，"
        "執行清單見 [manifest.json](manifest.json)。", "",
    ]
    lines.extend(_context_lines(result))
    lines.extend(_concept_lines(result))
    lines.extend(_clustering_lines(result))
    lines.extend(_comparison_lines(result))
    return "\n".join(lines).rstrip() + "\n"
