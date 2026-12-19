"""會議摘要中的單一組概念列舉、剪枝紀錄、候選與人物社群。"""
from experiment_common import display_names, yes_no


def _attributes(items):
    return "、".join(f"`{item}`" for item in items) if items else "（無）"


def _source_text(source, candidates_by_id):
    candidate = candidates_by_id.get(source.get("candidate_id"))
    label = (
        display_names(candidate["people"])
        if candidate else f"候選 {source.get('candidate_id')}"
    )
    return (
        f"{label}（候選 {source.get('candidate_id')}；初始概念 "
        f"{source.get('initial_concepts')}；關係屬性 "
        f"{source.get('relation_attributes')}；支持配對 "
        f"{len(source.get('supporting_pairs', []))} 筆）")


def _pruning_record_lines(records):
    lines = ["### 實際剪除分支", ""]
    if not records:
        lines.append("- 無剪除紀錄。")
        lines.append("")
        return lines
    for index, record in enumerate(records, start=1):
        lines.append(
            f"- 剪除 {index}：屬性組合 {_attributes(record.get('intent', []))}；"
            f"外延 {display_names(record.get('extent', []))}；"
            f"支持度 {record.get('support')}；門檻 "
            f"{record.get('threshold')}；對應未剪枝概念 "
            f"{record.get('unpruned_concept_id')}。")
    lines.append("")
    return lines


def group_lines(title, group, *, show_pruning_records=False):
    enumeration = group.get("enumeration") or {}
    counts = enumeration.get("counts") or {}
    settings = group.get("settings") or {}
    pruning = settings.get("pruning") or {}
    threshold = enumeration.get("minimum_support")
    if threshold is None:
        threshold = settings.get("support_threshold")
    lines = [
        f"## {title}", "",
        f"- 剪枝設定：啟用 {yes_no(pruning.get('enabled'))}；剪枝位置 "
        f"`{pruning.get('position')}`；支持度門檻 `{threshold}`；"
        f"列舉器版本 `{enumeration.get('enumerator_version')}`。",
        f"- 分支計數：保留概念 {counts.get('retained_concepts')}；走訪分支 "
        f"{counts.get('visited_branches')}；剪除分支 "
        f"{counts.get('pruned_branches')}。",
        "",
        "### 概念列舉", "",
    ]
    for concept in enumeration.get("concepts", []):
        lines.append(
            f"- 概念 {concept['id']}：外延 {display_names(concept['extent'])}；"
            f"支持度 {len(concept['extent'])}；意涵 "
            f"{_attributes(concept['intent'])}。")
    lines.append("")
    if show_pruning_records:
        lines.extend(_pruning_record_lines(enumeration.get("pruning_records", [])))
    candidates = (group.get("candidate_selection") or {}).get("candidates", [])
    by_id = {row["concept_id"]: row for row in candidates}
    clustering = group.get("clustering_result") or {}
    lines.extend(["### 候選與候選內分群", ""])
    for candidate in candidates:
        lines.append(
            f"- 候選 {candidate['concept_id']}：人物 "
            f"{display_names(candidate['people'])}；關係屬性 "
            f"{candidate['relation_attributes']}；初始概念 "
            f"{candidate['initial_concepts']}；支持配對 "
            f"{len(candidate['supporting_pairs'])} 筆；關係屬性縮小範圍："
            f"{yes_no(candidate.get('relation_attributes_narrowed'))}。")
    for community in clustering.get("communities", []):
        sources = "；".join(
            _source_text(source, by_id)
            for source in community.get("candidate_sources", []))
        lines.append(
            f"- 最終人物社群 {display_names(community['people'])}；"
            f"候選來源：{sources}。")
    lines.append(
        f"- 重疊成員：{display_names(clustering.get('overlapping_members', []))}。")
    lines.append("")
    return lines
