"""會議摘要中的第 1 輪與固定點概念格、候選及證據差異。"""
from three_context_rounds_evidence import (
    CATEGORY_LABELS, alias_brief, candidate_member_pairs, pair_text,
)
from three_context_rules import names, short


def _flag(value):
    return "是" if value else "否"


def _lattice_text(lattices):
    return "；".join(
        f"{CATEGORY_LABELS[category]} `{lattice['id']}`"
        f"（`{lattice['version']}`，{len(lattice['concepts'])} 個概念）"
        for category, lattice in lattices.items())


def _alias_brief(alias, alias_id):
    if not alias:
        return f"`{alias_id}`"
    return f"`{alias_id}`（{alias_brief(alias)}）"


def _alias_list(alias_ids, fixed_aliases, round1_aliases):
    if not alias_ids:
        return "無"
    return "、".join(
        _alias_brief(
            fixed_aliases.get(alias_id) or round1_aliases.get(alias_id),
            alias_id)
        for alias_id in alias_ids)


def _candidate_text(candidate):
    pairs = candidate_member_pairs(candidate)
    per_member = "；".join(
        f"{short(member)}：{pair_text(pair_list)}"
        for member, pair_list in sorted(pairs.items()))
    return (
        f"{names(candidate['people'])}（{candidate['candidate_label']}；"
        f"來源別名 {len(candidate['source_aliases'])} 個；"
        f"支持配對 {per_member or '無'}）")


def _same_member_lines(entry, round1_aliases, fixed_aliases):
    lines = [
        f"- 成員相同候選 {names(entry['people'])}"
        f"（成員相同：是；證據改變：{_flag(entry['evidence_changed'])}）。"]
    intent = entry["intent"]
    added_intent = "、".join(f"`{item}`" for item in intent["added"]) or "無"
    removed_intent = (
        "、".join(f"`{item}`" for item in intent["removed"]) or "無")
    lines.append(
        f"  - 內涵變化：新增 {len(intent['added'])} 項（{added_intent}）；"
        f"移除 {len(intent['removed'])} 項（{removed_intent}）；"
        f"已改變：{_flag(intent['changed'])}。")
    aliases = entry["source_aliases"]
    lines.append(
        f"  - 來源別名變化：新增 {len(aliases['added'])} 個"
        f"（{_alias_list(aliases['added'], fixed_aliases, round1_aliases)}）；"
        f"移除 {len(aliases['removed'])} 個"
        f"（{_alias_list(aliases['removed'], fixed_aliases, round1_aliases)}）；"
        f"未變 {len(aliases['unchanged'])} 個；"
        f"已改變：{_flag(aliases['changed'])}。")
    pair_lines = []
    for alias_id, change in sorted(
            entry["supporting_pairs_by_alias"].items()):
        if not change["changed"]:
            continue
        alias = fixed_aliases.get(alias_id) or round1_aliases.get(alias_id)
        pair_lines.append(
            f"  - 支持配對變化（依別名）{_alias_brief(alias, alias_id)}："
            f"新增 {pair_text(change['added'])}；"
            f"移除 {pair_text(change['removed'])}。")
    if pair_lines:
        lines.extend(pair_lines)
    else:
        lines.append("  - 支持配對變化（依別名）：無。")
    return lines


def _comparison_status_lines(comparison):
    diff = comparison["candidates"]
    if comparison["comparable"]:
        return [
            f"- 對照狀態：{comparison['status_label']}"
            f"（`{comparison['status']}`）；候選差異：{diff['status_label']}"
            f"（`{diff['status']}`）；新增 {len(diff['added'])}、"
            f"消失 {len(diff['removed'])}、"
            f"成員相同 {len(diff['same_members'])}。"]
    return [
        f"- 對照狀態：{comparison['status_label']}"
        f"（`{comparison['status']}`）；候選差異：{diff['status_label']}"
        f"（`{diff['status']}`）；固定點一側："
        f"{comparison['fixed_point']['status_label']}"
        f"（`{comparison['fixed_point']['status']}`）。"]


def _basis_lines(basis):
    initial = "、".join(
        f"{CATEGORY_LABELS[category]} `{lattice['id']}`"
        f"（`{lattice['version']}`）"
        for category, lattice in basis["initial_lattices"].items())
    return [
        "- 共用基礎：兩側使用相同物件、初始概念格（"
        f"{initial}）、關係方向（{len(basis['selected_directions'])} 個）、"
        f"配對版本（{len(basis['pair_versions'])} 筆）、候選規則 "
        f"`{basis['candidate_rule']}` 與最小群規模 "
        f"`{basis['minimum_size']}`。"]


def _comparable_lines(comparison):
    diff = comparison["candidates"]
    round1 = comparison["round1"]
    fixed = comparison["fixed_point"]
    fixed_aliases = {
        alias["alias_id"]: alias
        for alias in (fixed["sources"] or {}).get("aliases", [])}
    round1_aliases = {
        alias["alias_id"]: alias
        for alias in (round1["sources"] or {}).get("aliases", [])}
    added = "；".join(
        _candidate_text(candidate) for candidate in diff["added"]) or "無"
    removed = "；".join(
        _candidate_text(candidate) for candidate in diff["removed"]) or "無"
    lines = [
        f"- 新增候選：{added}。",
        f"- 消失候選：{removed}。",
    ]
    if not diff["same_members"]:
        lines.append("- 成員相同候選：無。")
    for entry in diff["same_members"]:
        lines.extend(_same_member_lines(
            entry, round1_aliases, fixed_aliases))
    return lines


def _not_comparable_lines(comparison):
    round1_candidates = comparison["round1"]["candidates"]
    retained = (
        "、".join(names(item["people"]) for item in round1_candidates)
        or "空")
    fixed_label = comparison["fixed_point"]["status_label"]
    diagnostics = comparison.get("diagnostics") or {}
    rows = diagnostics.get("rounds") or []
    span = f"第 1 至 {len(rows)} 輪" if rows else "無"
    return [
        f"- 第 1 輪候選保留：{retained}"
        f"（一輪對照候選 {len(round1_candidates)} 個）。",
        f"- 固定點一側：{fixed_label}（未產生固定點候選與概念格）。",
        f"- 完成各輪診斷：{span}（已附於 result.json "
        f"`{diagnostics.get('source_path', 'rounds')}`，"
        "逐輪摘要見本節「逐輪縮放」）。",
    ]


def comparison_lines(result):
    comparison = result.get("round_comparison")
    if not comparison:
        return []
    round1 = comparison["round1"]
    fixed = comparison["fixed_point"]
    lines = [
        *_comparison_status_lines(comparison),
        *_basis_lines(comparison["basis"]),
    ]
    if round1["lattices"]:
        lines.append(f"- 第 1 輪概念格：{_lattice_text(round1['lattices'])}。")
    else:
        lines.append("- 第 1 輪概念格：未執行。")
    if fixed["lattices"]:
        lines.append(
            f"- 固定點概念格（第 {fixed['round']} 輪）："
            f"{_lattice_text(fixed['lattices'])}。")
    else:
        lines.append(f"- 固定點概念格：{fixed['status_label']}。")
    if comparison["comparable"]:
        lines.extend(_comparable_lines(comparison))
    else:
        lines.extend(_not_comparable_lines(comparison))
    return lines
