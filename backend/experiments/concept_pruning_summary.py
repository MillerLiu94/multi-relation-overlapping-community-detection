"""輸出六人未剪枝與剪枝研究對照單次執行的會議摘要。"""
from concept_pruning_group_summary import group_lines
from experiment_common import display_names, yes_no


def _optional(value):
    return "（無）" if value is None else value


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
        f"（sha256 `{context['sha256']}`）；執行命令：`{result['command']}`。",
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
        f"（E4 執行 `{baseline.get('e4_run_id')}`"
        + (f"；候選範圍對照執行 `{baseline.get('candidate_scope_run_id')}`"
           if baseline.get("candidate_scope_run_id") else "")
        + f"）；紀錄 "
        f"[{baseline['record']['path']}]({baseline['record']['path']})"
        f"（sha256 `{baseline['record']['sha256']}`）。",
        f"- 封存矩陣：{summary['matrix_people']} 位人物 × "
        f"{summary['matrix_columns']} 欄（原有屬性 "
        f"{summary['original_attribute_count']} 欄、關係屬性 "
        f"{summary['relation_attribute_count']} 欄）；距離矩陣 "
        f"{summary['distance_people']} 人 × {summary['distance_matrix_size']} 人。",
        f"- 距離矩陣人物順序：{display_names(distance.get('people', []))}；"
        f"距離門檻 `{distance.get('threshold')}`；最小群規模 "
        f"`{distance.get('minimum_size')}`；距離模式 "
        f"`{distance.get('distance_mode')}`；權重 `{distance.get('weights')}`。",
        f"- 分群演算法版本 `{distance.get('algorithm_version')}`；候選內分群版本 "
        f"`{distance.get('candidate_clustering_version')}`；分群規則 "
        f"`{distance.get('candidate_clustering_rule')}`。",
        f"- 列舉器版本 `{settings.get('enumerator_version')}`；支持度門檻 "
        f"`{settings.get('support_threshold')}`；封存脈絡剪枝啟用："
        f"{yes_no((settings.get('pruning') or {}).get('enabled'))}；剪枝位置 "
        f"`{(settings.get('pruning') or {}).get('position')}`。",
        f"- 執行環境：Python {environment.get('python_version')}"
        f"（{environment.get('python_implementation')}）、"
        f"{environment.get('platform')}。",
        "",
    ]


def _comparison_lines(result):
    lines = ["## 兩組一致性核對與驗收", ""]
    comparison = result.get("pruning_comparison") or {}
    if comparison:
        shared = comparison.get("shared") or {}
        clustering = shared.get("clustering") or {}
        pruned_settings = (
            (comparison.get("settings") or {}).get("pruned") or {})
        lines.append(
            f"- 共用封存脈絡 `{shared.get('context_sha256')}`；矩陣 sha256 "
            f"`{shared.get('matrix_sha256')}`；距離矩陣 sha256 "
            f"`{shared.get('distance_sha256')}`；推理來源階段 "
            f"`{_optional(shared.get('source_stage'))}`。")
        lines.append(
            f"- 共用設定：支持度門檻／最小群規模 "
            f"`{shared.get('minimum_size')}`；距離門檻 "
            f"`{shared.get('distance_threshold')}`；候選內分群版本 "
            f"`{clustering.get('candidate_clustering_version')}`；剪枝組位置 "
            f"`{(pruned_settings.get('pruning') or {}).get('position')}`。")
        lines.append(
            "- 兩組達門檻概念、候選、社群與來源比對："
            f"{_checks_text(comparison.get('checks') or {})}。")
        pruned_formal = comparison.get("formal_e5_comparison")
        if pruned_formal is not None:
            lines.append(
                "- 剪枝組正式 E5 基準比對（達門檻概念與候選）："
                f"{_checks_text(pruned_formal.get('checks') or {})}。")
    formal = result.get("formal_e5_comparison")
    if formal is not None:
        lines.append(
            f"- 正式 E5 基準未剪枝：{yes_no(formal.get('formal_e5_is_unpruned'))}；"
            f"未剪枝組比對檢查：{_checks_text(formal.get('checks') or {})}。")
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


def _benchmark_lines(result):
    selection = result.get("benchmark_selection")
    if not isinstance(selection, dict):
        return []
    metrics = selection.get("metrics") or {}
    record = selection.get("selection_record") or {}
    return [
        "## 計時輸入選定", "",
        f"- 選定輸入 `{selection.get('selected_key')}`；資料版本 "
        f"`{selection.get('selected_data_version')}`；選定紀錄 "
        f"[{record.get('path')}]({record.get('path')})"
        f"（sha256 `{record.get('sha256')}`）；於基準執行與計時前完成。",
        f"- 脈絡規模：{metrics.get('people')} 位人物 × "
        f"{metrics.get('columns')} 欄（{metrics.get('matrix_cells')} 格）；"
        f"關係屬性 {metrics.get('relation_attributes')} 欄；未剪枝概念 "
        f"{metrics.get('retained_concepts')} 個；候選人物集合 "
        f"{metrics.get('candidate_count')} 個；可剪分支 "
        f"{metrics.get('pruned_branches')} 筆；低支持度概念 "
        f"{metrics.get('low_support_concept_count')} 個。",
        "",
    ]


def meeting_summary(result):
    benchmark = isinstance(result.get("benchmark_selection"), dict)
    lines = [
        ("# 一輪 RCA 縮放後 Apriori 剪枝：較大合成計時脈絡未剪枝基準"
         if benchmark else
         "# 一輪 RCA 縮放後 Apriori 剪枝：六人未剪枝基準與剪枝對照"), "",
        f"重跑封存脈絡：`{result['rerun_command']}`", "",
        f"執行識別：`{result['run_id']}`；建立時間：`{result['created_at']}`；"
        f"整體驗收：{'通過' if result['acceptance']['passed'] else '未通過'}。", "",
        "完整設定見 [settings.json](settings.json)，可機讀結果見 "
        "[result.json](result.json)，封存脈絡見 [context.json](context.json)，"
        "執行清單見 [manifest.json](manifest.json)。", "",
    ]
    lines.extend(_benchmark_lines(result))
    lines.extend(_context_lines(result))
    comparison = result.get("pruning_comparison")
    if isinstance(comparison, dict) and comparison.get("groups"):
        groups = comparison["groups"]
        lines.extend(group_lines(
            "未剪枝組：完整未剪枝概念列舉", groups["unpruned"]))
        lines.extend(group_lines(
            "剪枝組：列舉期間剪枝", groups["pruned"],
            show_pruning_records=True))
    else:
        lines.extend(group_lines("未剪枝組：完整未剪枝概念列舉", result))
    lines.extend(_comparison_lines(result))
    return "\n".join(lines).rstrip() + "\n"
