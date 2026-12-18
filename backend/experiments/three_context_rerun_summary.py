"""產生提高輪數上限重跑紀錄的會議摘要。"""
from three_context_rounds_evidence import (
    CATEGORY_LABELS, candidate_member_pairs, pair_text,
)
from three_context_rules import names

SCRIPT = "backend/experiments/run_three_context_rerun.py"


def _flag(value):
    return "是" if value else "否"


def _direction_text(row):
    return (
        f"`{row['direction_id']}`（配對版本 `{row['pair_version']}`，"
        f"涵蓋 `{row['coverage']}`，缺席判讀 `{row['absence_interpretation']}`，"
        f"反向沿用正向涵蓋：{_flag(row['transpose_inherited'])}，"
        f"完整：{_flag(row['input_complete'])}）")


def _object_counts(objects):
    return "、".join(
        f"{CATEGORY_LABELS[category]} {len(objects[category])}"
        for category in ("people", "courses", "communities")
        if category in objects)


def _context_counts(contexts):
    return "、".join(
        f"{CATEGORY_LABELS[category]} {contexts[category].get('rows')} 列"
        for category in ("people", "courses", "communities")
        if category in contexts)


def _lattices_text(lattices):
    return "；".join(
        f"{CATEGORY_LABELS[category]} `{lattice['id']}`"
        f"（`{lattice['version']}`，{len(lattice['concepts'])} 個概念）"
        for category, lattice in lattices.items())


def _input_text(inputs):
    return "、".join(
        f"{label} `{inputs[key]['path']}`（sha256 `{inputs[key]['sha256']}`）"
        for key, label in (
            ("turtle", "RDF 快照"), ("metadata", "中繼資料"),
            ("handoff", "配對交接")))


def _source_lines(result):
    reference = result["source_record"]
    old_rounds = reference["rounds"]
    count = len(old_rounds)
    pointers = "、".join(f"`{row['pointer']}`" for row in old_rounds)
    return [
        "## 原執行紀錄", "",
        f"- 原執行：`{reference['run_id']}`；案例 `{reference['case']}`；"
        f"原輪數上限 `{reference['max_rounds']}`；狀態 "
        f"`{reference['status']}`（{reference['status_label']}）。",
        f"- 原紀錄：[result.json]({reference['result_path']})"
        f"（sha256 `{reference['result_sha256']}`）；案例結果路徑 "
        f"`/cases/{reference['case']}/result`。",
        f"- 原第 1 至 {count} 輪指標：{pointers}；原紀錄未改寫，"
        "仍可用來核對原輪數上限及原診斷。",
        "",
    ]


def _retrieved_lines(result, basis):
    inference = basis.get("inference_source") or {}
    metadata = inference.get("dataset_metadata") or {}
    analysis = inference.get("source_analysis") or {}
    source = result["source_record"]
    new_max = next(iter(result["cases"].values()))["max_rounds"]
    return [
        "## 取回的固定輸入與設定", "",
        f"- 固定輸入：{_input_text(basis['inputs'])}；新紀錄沿用相同內容與路徑。",
        f"- 資料集 `{basis['dataset_id']}`；資料版本 `{basis['data_version']}`。",
        f"- 推理來源：`{inference.get('input_source')}`"
        f"（RDF 快照 sha256 `{inference.get('rdf_snapshot', {}).get('sha256')}`；"
        f"中繼資料產生器 `{metadata.get('generator_version')}`、"
        f"狀態 `{metadata.get('generation_status')}`；規則版本 "
        f"`{analysis.get('rule_version')}`、策略版本 "
        f"`{analysis.get('strategy_version')}`、Schema 版本 "
        f"`{analysis.get('schema_version')}`）。",
        f"- 物件：{_object_counts(basis['objects'])}。",
        f"- 形式脈絡：{_context_counts(basis['formal_contexts'])}。",
        f"- 初始概念格：{_lattices_text(basis['initial_lattices'])}。",
        "- 選用方向與涵蓋判定：" + "；".join(
            _direction_text(row) for row in basis["selected_directions"]) + "。",
        f"- 候選規則 `{basis['candidate_rule']}`；最小群規模 "
        f"`{basis['minimum_size']}`；縮放規則 `{basis['scaling_rule']}`；"
        f"沿用原關係選用設定，僅將最大輪數由 `{basis['max_rounds']}` 調整為 "
        f"`{new_max}`。",
        "",
    ]


def _round_line(record):
    comparison = record["comparison_with_previous"]
    versions = "、".join(
        f"{CATEGORY_LABELS[category]} `{record['lattice_versions'][category]}`"
        for category in ("people", "courses", "communities")
        if category in record["lattice_versions"])
    return (
        f"- 第 {record['round']} 輪：概念格版本 {versions}；"
        f"新增別名 {len(record['new_aliases'])} 個；"
        f"與前輪概念格相同：{_flag(comparison['same_lattices'])}、"
        f"關係欄相同：{_flag(comparison['same_relational_columns'])}；"
        f"固定點判定：{_flag(record['fixed_point_detected'])}。")


def _candidate_lines(result, case_result):
    rounds = case_result["rounds"]
    candidates = case_result["candidates"]
    lines = []
    if case_result["fixed_point_reached"]:
        if len(candidates) == 1:
            candidate = candidates[0]
            lines.append(
                f"- 固定點輪次 `{case_result['fixed_point_round']}`；唯一候選："
                f"{names(candidate['extent'])}（{candidate['candidate_label']}）。")
            pairs = candidate_member_pairs(candidate)
            support = "；".join(
                f"{member}：{pair_text(pair_list)}"
                for member, pair_list in sorted(pairs.items()))
            if support:
                lines.append(f"- 成員支持配對：{support}。")
        else:
            lines.append(
                f"- 固定點輪次 `{case_result['fixed_point_round']}`；"
                f"固定點候選 {len(candidates)} 個。")
    else:
        lines.append(
            f"- 固定點：{case_result['status_label']}"
            f"（`{case_result['status']}`）；已執行 {len(rounds)} 輪。")
    return lines


def _rerun_lines(result, basis):
    case_key, case = next(iter(result["cases"].items()))
    case_result = case["result"]
    reference = result["source_record"]
    rounds = case_result["rounds"]
    round1 = case_result["round1"]["candidates"]
    round1_text = "、".join(
        names(row["people"]) for row in round1) or "空"
    old_count = len(basis["original_rounds"])
    same_old = rounds[:old_count] == basis["original_rounds"]
    lines = [
        "## 重跑結果", "",
        f"- 從第 0 輪（初始概念格）重新計算；輪數上限 "
        f"`{case_result['max_rounds']}`；已執行 `{case_result['rounds_executed']}` "
        f"輪；狀態 `{case_result['status']}`（{case_result['status_label']}）。",
    ]
    lines.extend(_candidate_lines(result, case_result))
    lines.append(
        f"- 第 1 輪候選保留：{round1_text}"
        f"（一輪對照候選 {len(round1)} 個）。")
    lines.extend([
        "- 逐輪診斷：", "",
        *[_round_line(record) for record in rounds],
        "",
        f"- 原第 1 至 {old_count} 輪可查回："
        f"[result.json]({reference['result_path']}) 的 "
        f"`/cases/{case_key}/result/rounds`；重跑第 1 至 {old_count} 輪"
        f"與原紀錄相同：{_flag(same_old)}。",
        f"- 完整逐輪診斷見 result.json `cases/{case_key}/result/rounds`，"
        "含各輪概念格版本、欄位、別名與支持配對。",
    ])
    return lines


def rerun_meeting_summary(result, basis):
    case_key, case = next(iter(result["cases"].items()))
    lines = [
        "# 三類別 RCA 提高輪數上限重跑", "",
        f"重跑：`python {SCRIPT} <原紀錄目錄> --case {case_key} "
        f"--max-rounds {case['max_rounds']}`", "",
        f"執行識別：`{result['run_id']}`；建立時間：`{result['created_at']}`；"
        f"整體驗收：{'通過' if result['acceptance']['passed'] else '未通過'}。", "",
        "完整設定見 [settings.json](settings.json)，可機讀結果見 [result.json](result.json)，"
        "執行清單見 [manifest.json](manifest.json)。", "",
    ]
    lines.extend(_source_lines(result))
    lines.extend(_retrieved_lines(result, basis))
    lines.extend(_rerun_lines(result, basis))
    return "\n".join(lines).rstrip() + "\n"
