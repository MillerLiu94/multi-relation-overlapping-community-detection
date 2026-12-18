"""輸出三類別 RCA 第 1 輪快照的會議摘要。"""
from three_context_rules import names, short

CATEGORY_LABELS = {"people": "人物", "courses": "課程", "communities": "社團"}
EXCLUSION_LABELS = {
    "covers_all_people": "涵蓋全體人物",
    "below_minimum_size": "未達最小群規模",
    "no_relation_attributes": "沒有關係屬性",
}


def _flag(value):
    return "是" if value else "否"


def _extent_names(concept):
    return tuple(sorted(short(uri) for uri in concept["objects"]))


def _direction_text(row):
    return (f"`{row['direction_id']}`（版本 `{row['pair_version']}`，"
            f"{row['label']}，反向沿用正向涵蓋：{_flag(row['transpose_inherited'])}）")


def _input_lines(case, result):
    inputs = case["inputs"]
    return [
        f"- 狀態：`{result['status']}`（{result['status_label']}）；"
        f"資料版本 `{case['data_version']}`；最小群規模 `{case['minimum_size']}`。",
        f"- 輸入：[{inputs['turtle']['path']}]({inputs['turtle']['path']})"
        f"（sha256 `{inputs['turtle']['sha256']}`）、"
        f"[{inputs['metadata']['path']}]({inputs['metadata']['path']})、"
        f"[{inputs['handoff']['path']}]({inputs['handoff']['path']})。",
        "- 初始概念格：" + "；".join(
            f"{CATEGORY_LABELS[category]} `{lattice['id']}`（`{lattice['version']}`）"
            for category, lattice in result["initial_lattices"].items()) + "。",
        "- 選用方向：" + "；".join(
            _direction_text(row) for row in result["selected_directions"]) + "。",
        "- 推理來源：" + str(result.get("inference_source", {}).get("input_source"))
        + "。",
    ]


def _sparse_lines(case):
    result = case["result"]
    lines = ["### 第 1 輪快照重點", ""]
    concept = next((item for item in result["round1"]["lattices"]["people"]["concepts"]
                    if _extent_names(item) == ("P", "Q")), None)
    alias = next((item for item in result["round1"]["aliases"]
                  if item["relation_type"] == "membership"
                  and item["direction"] == "forward"
                  and item["source_category"] == "people"
                  and tuple(short(uri) for uri in item["target_extent"]) == ("X",)), None)
    lines.append(f"- 由社團 X 得到人物概念 P／Q：{_flag(concept is not None)}。")
    if alias is not None:
        pairs = "；".join(
            f"{short(obj)}：" + "、".join(
                f"{short(pair[0])}–{short(pair[1])}" for pair in pair_list)
            for obj, pair_list in alias["supporting_pairs_by_object"].items())
        lines.append(
            f"- 來源別名 `{alias['alias_id']}`：目標概念 `{alias['target_concept']['id']}`"
            f"（外延 {names(alias['target_extent'])}），讀取第 {alias['read_round']} 輪，"
            f"格版本 `{alias['input_lattice_version']}`，支持配對 {pairs}。")
    for category, context in result["round1"]["contexts"].items():
        lattice = result["round1"]["lattices"][category]
        lines.append(
            f"- {CATEGORY_LABELS[category]}：第 1 輪概念 {len(lattice['concepts'])} 個，"
            f"原有欄 {len(context['original_columns'])} 欄、關係欄 "
            f"{len(context['relational_columns'])} 欄分開保留。")
    all_column = next((column for column in
                       result["round1"]["contexts"]["people"]["relational_columns"]
                       if len(column["objects"]) == 5), None)
    if all_column is not None:
        aliases = "、".join(
            f"{item['relation_type']}:{item['direction']}"
            for item in all_column["aliases"])
        lines.append(
            f"- 合併欄位 `{all_column['column_id']}` 保留 {len(all_column['aliases'])} "
            f"個來源別名：{aliases}。")
    candidates = result["candidates"]
    candidate_text = ("空" if not candidates else
                      "；".join(names(row["extent"]) for row in candidates))
    excluded = "；".join(
        f"{names(row['extent'])}（{EXCLUSION_LABELS.get(row['exclusion_reason'], row['exclusion_reason'])}）"
        for row in result["round1"]["excluded_concepts"])
    lines.append(
        f"- 第 1 輪候選：{candidate_text}（一輪對照候選 {len(candidates)} 個）；"
        f"排除診斷：{excluded}。")
    return lines


def _incomplete_lines(case):
    result = case["result"]
    lines = ["### 輸入不完整診斷", "",
             f"- 原因：{result['reason']}",
             f"- 第 1 輪結果：未執行縮放（`round1` 為空），候選產生已停止。"]
    for item in result["diagnostics"]["insufficient_directions"]:
        lines.append(
            f"- `{item['direction_id']}`：{item['reason']}"
            f"（未知配對 {item['unknown_pair_count']} 筆，涵蓋 `{item['coverage']}`，"
            f"缺席語意 `{item['absence_interpretation']}`）。")
    return lines


def _membership_off_lines(case):
    result = case["result"]
    relations = sorted({row["relation_type"] for row in result["round1"]["aliases"]})
    extents = "；".join(
        names(concept["objects"])
        for concept in result["round1"]["lattices"]["people"]["concepts"])
    return [
        "### 關閉社團成員關係兩方向", "",
        f"- 關係欄來源類型：{'、'.join(relations) if relations else '（空）'}。",
        f"- 人物第 1 輪概念外延：{extents}。",
        f"- 第 1 輪候選數：{len(result['candidates'])}。",
    ]


def meeting_summary(result):
    rules = result["rules"]
    lines = [
        "# 三類別 RCA 第 1 輪快照與配對判讀", "",
        f"重跑：`python {result['script']}`", "",
        f"執行識別：`{result['run_id']}`；建立時間：`{result['created_at']}`；"
        f"整體驗收：{'通過' if result['acceptance']['passed'] else '未通過'}。", "",
        "完整設定見 [settings.json](settings.json)，可機讀結果見 [result.json](result.json)，"
        "執行清單見 [manifest.json](manifest.json)。", "",
        "## 對照規則", "",
        f"- 縮放：{rules['scaling']}。",
        f"- 來源別名：{rules['aliases']}。",
        f"- 配對判讀：{rules['handoff']}。",
        f"- 候選規則：{rules['candidate_condition']}（標記「{rules['candidate_label']}」）。", "",
    ]
    cases = result["cases"]
    sparse = cases["threeContextSparse"]
    dense = cases["threeContextDense"]
    lines.extend(["## 三類別案例（稀疏交接）", ""])
    lines.extend(_input_lines(sparse, sparse["result"]))
    lines.extend(["", *_sparse_lines(sparse), ""])
    lines.extend([
        "## 三類別案例（完整判讀交接）", "",
        f"- 與稀疏交接第 1 輪結果相同：{_flag(dense['result'] == sparse['result'])}。", "",
    ])
    incomplete = cases["threeContextIncomplete"]
    lines.extend(["## 三類別案例（輸入不完整診斷）", ""])
    lines.extend(_input_lines(incomplete, incomplete["result"]))
    lines.extend(["", *_incomplete_lines(incomplete), ""])
    off = cases["threeContextMembershipOff"]
    lines.extend(["## 三類別案例（關閉社團成員兩方向）", ""])
    lines.extend(_input_lines(off, off["result"]))
    lines.extend(["", *_membership_off_lines(off), ""])
    from three_context_rounds_summary import rounds_sections
    lines.extend(rounds_sections(result))
    return "\n".join(lines).rstrip() + "\n"
