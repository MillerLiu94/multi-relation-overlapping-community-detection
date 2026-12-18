"""多輪三類別與兩類別收斂案例的會議摘要段落。"""
from three_context_rules import names, short

CATEGORY_LABELS = {"people": "人物", "courses": "課程", "communities": "社團"}


def _flag(value):
    return "是" if value else "否"


def _direction_text(row):
    return (f"`{row['direction_id']}`（版本 `{row['pair_version']}`，"
            f"{row['label']}，反向沿用正向涵蓋：{_flag(row['transpose_inherited'])}）")


def _input_lines(case, result):
    inputs = case["inputs"]
    return [
        f"- 狀態：`{result['status']}`（{result['status_label']}）；"
        f"資料版本 `{case['data_version']}`；輪數上限 `{result['max_rounds']}`；"
        f"最小群規模 `{case['minimum_size']}`。",
        f"- 輸入：[{inputs['turtle']['path']}]({inputs['turtle']['path']})"
        f"（sha256 `{inputs['turtle']['sha256']}`）、"
        f"[{inputs['metadata']['path']}]({inputs['metadata']['path']})、"
        f"[{inputs['handoff']['path']}]({inputs['handoff']['path']})。",
        "- 初始概念格：" + "；".join(
            f"{CATEGORY_LABELS[category]} `{lattice['id']}`"
            f"（`{lattice['version']}`）"
            for category, lattice in result["initial_lattices"].items()) + "。",
        "- 選用方向：" + "；".join(
            _direction_text(row) for row in result["selected_directions"]) + "。",
        "- 推理來源：" + str(result.get("inference_source", {}).get("input_source"))
        + "。",
    ]


def _extent_names(concepts):
    return {
        tuple(sorted(short(uri) for uri in concept["objects"]))
        for concept in concepts if concept["objects"]
    }


def _added_extents(previous, current):
    return sorted(_extent_names(current["concepts"])
                  - _extent_names(previous["concepts"]))


def _extent_text(extents):
    return "、".join("／".join(extent) for extent in extents)


def _alias_brief(alias):
    return (f"{alias['relation_type']}:{alias['direction']}→"
            f"{CATEGORY_LABELS[alias['target_category']]}"
            f"[{names(alias['target_extent'])}]")


def _round_lines(result):
    lines = []
    rounds = result["rounds"]
    for record in rounds:
        number = record["round"]
        previous = (result["initial_lattices"] if number == 1
                    else rounds[number - 2]["lattices"])
        added = []
        for category in result["objects"]:
            extents = _added_extents(
                previous[category], record["lattices"][category])
            if extents:
                added.append(
                    f"{CATEGORY_LABELS[category]} {_extent_text(extents)}")
        aliases = "、".join(
            _alias_brief(alias) for alias in record["new_aliases"])
        fixed_text = ("；判定固定點" if record["fixed_point_detected"]
                      else "；尚未收斂")
        lines.append(
            f"- 第 {number} 輪：新增概念外延 "
            + ("；".join(added) if added else "無")
            + f"；新增別名 {len(record['new_aliases'])} 個"
            + (f"（{aliases}）" if aliases else "")
            + f"{fixed_text}。")
    return lines


def _support_detail(alias):
    per_object = "；".join(
        f"{short(obj)}：" + "、".join(
            f"{short(pair[0])}–{short(pair[1])}" for pair in pairs)
        for obj, pairs in alias["supporting_pairs_by_object"].items())
    return f"- 固定點新增別名 `{alias['alias_id']}`（{_alias_brief(alias)}）：{per_object}。"


def _member_pairs(candidate):
    per_member = {}
    for per_object in candidate["supporting_pairs_by_alias"].values():
        for obj, pairs in per_object.items():
            per_member.setdefault(short(obj), set()).update(
                (short(pair[0]), short(pair[1])) for pair in pairs)
    return "；".join(
        f"{member}：" + "、".join(f"{a}–{b}" for a, b in sorted(pairs))
        for member, pairs in sorted(per_member.items()))


def _candidate_name(row):
    return names(row["extent"])


def _outcome_lines(result, case_key, acceptance=None):
    fixed = result["fixed_point"]
    lines = []
    if fixed["reached"]:
        candidates = fixed["candidates"]
        lines.extend([
            f"- 固定點：第 {fixed['round']} 輪（{fixed['status_label']}）；"
            f"三類概念格完整保存；固定點候選 {len(candidates)} 個、"
            f"排除診斷 {len(fixed['excluded_concepts'])} 筆。",
            f"- 第 1 輪對照候選（保留）："
            f"{'、'.join(_candidate_name(row) for row in result['round1']['candidates']) or '空'}。",
            "- 固定點候選："
            + ("、".join(_candidate_name(row) for row in candidates) if candidates else "無")
            + "。",
        ])
        for candidate in candidates:
            lines.append(
                f"- 候選 `{candidate['candidate_label']}` "
                f"{_candidate_name(candidate)} 逐成員支持配對："
                f"{_member_pairs(candidate)}。")
        lines.extend(_support_detail(alias)
                     for alias in fixed["new_aliases"])
    else:
        lines.extend([
            f"- 固定點：{fixed['status_label']}（`{fixed['status']}`）；"
            f"輪數上限 {result['max_rounds']}，已完成 "
            f"{result['rounds_executed']} 輪並保存第 1 至 "
            f"{result['rounds_executed']} 輪診斷。",
            f"- 固定點候選：未產生（未收斂不產生固定點候選）；"
            f"第 1 輪對照候選保留："
            f"{'、'.join(_candidate_name(row) for row in result['round1']['candidates']) or '空'}。",
        ])
    check = (acceptance or {}).get("checks", {}).get(
        "two_category_fifth_probe_same_columns_and_lattices")
    if case_key == "twoCategoryConvergence" and check is not None:
        lines.append(
            f"- 第 5 輪驗收探測：欄位與概念格與第 4 輪相同：{_flag(check)}。")
    return lines


def _case_lines(case_key, case, acceptance=None):
    result = case["result"]
    lines = [f"## {case['label']}", ""]
    lines.extend(_input_lines(case, result))
    lines.extend(["", "### 逐輪縮放", "", *_round_lines(result), ""])
    lines.extend([
        "### 固定點與候選", "",
        *_outcome_lines(result, case_key, acceptance), ""])
    return lines


def rounds_sections(result):
    keys = ("twoCategoryConvergence", "threeContextFixedPoint",
            "threeContextLimitFour", "threeContextMembershipOffRounds")
    lines = ["# 多輪同步縮放、固定點與輪數上限", ""]
    rules = result["rules"]
    lines.extend([
        f"- 多輪縮放：{rules.get('multi_round_scaling', rules['scaling'])}。",
        f"- 固定點：{rules.get('fixed_point_rule', '三類概念格與累積關係欄皆與前一輪相同')}。",
        f"- 固定點候選標記：`{rules.get('fixed_point_candidate_label', '固定點候選')}`。",
        "",
    ])
    acceptance = result.get("acceptance")
    for key in keys:
        case = result["cases"].get(key)
        if case is not None:
            lines.extend(_case_lines(key, case, acceptance))
    return lines
