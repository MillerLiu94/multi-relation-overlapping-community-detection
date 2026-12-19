"""以人物、屬性與來源身分建立不受列舉順序影響的比較鍵。"""
from experiment_common import dict_or_empty, short, short_tuple


def people_names(uris):
    return short_tuple(uris)


def full_people(uris):
    return tuple(sorted(uris))


def concept_key(concept):
    extent = concept.get("extent", concept.get("objects", []))
    intent = concept.get("intent", concept.get("attributes", []))
    return full_people(extent), tuple(sorted(intent))


def concept_keys(concepts):
    return {concept_key(concept) for concept in concepts}


def candidate_key(candidate):
    return (
        full_people(candidate.get("people", candidate.get("extent", []))),
        tuple(sorted(candidate.get("intent", []))),
        tuple(sorted(candidate.get("relation_attributes", []))),
        tuple(sorted(candidate.get("initial_concepts", []))),
        tuple(sorted(tuple(pair) for pair in candidate.get("supporting_pairs", []))),
        full_people(candidate.get("original_attribute_people", [])),
        candidate.get("relation_attributes_narrowed"),
    )


def candidate_keys(candidates):
    return {candidate_key(candidate) for candidate in candidates}


def candidate_map(candidates, field):
    getters = {
        "relation_attributes": lambda row: tuple(sorted(row.get("relation_attributes", []))),
        "supporting_pairs": lambda row: tuple(sorted(
            tuple(pair) for pair in row.get("supporting_pairs", []))),
        "sources": lambda row: (
            tuple(sorted(row.get("initial_concepts", []))),
            tuple(sorted(row.get("relation_attributes", []))),
            tuple(sorted(tuple(pair) for pair in row.get("supporting_pairs", []))),
        ),
        "intent": lambda row: tuple(sorted(row.get("intent", []))),
    }
    if field not in getters:
        raise ValueError(f"未知候選欄位：{field}")
    getter = getters[field]
    rows = []
    for candidate in candidates:
        base = (
            full_people(candidate.get("people", candidate.get("extent", []))),
            tuple(sorted(candidate.get("intent", []))),
            tuple(sorted(candidate.get("initial_concepts", []))),
        )
        rows.append((base, getter(candidate)))
    return sorted(rows, key=repr)


def _source_key(source, candidates_by_id):
    candidate = candidates_by_id.get(source.get("candidate_id"))
    candidate_value = candidate_key(candidate) if isinstance(candidate, dict) else None
    fields = (
        tuple(sorted(source.get("initial_concepts", []))),
        tuple(sorted(source.get("relation_attributes", []))),
        tuple(sorted(tuple(pair) for pair in source.get("supporting_pairs", []))),
    )
    return candidate_value, fields


def community_sources(community, candidates_by_id):
    keys = [_source_key(source, candidates_by_id)
            for source in community.get("candidate_sources", [])]
    return tuple(sorted(keys, key=repr))


def community_keys(communities, candidates):
    by_id = {candidate.get("concept_id"): candidate for candidate in candidates}
    return {
        (full_people(group.get("people", [])),
         community_sources(group, by_id))
        for group in communities
    }


def community_members(communities):
    return {full_people(group.get("people", [])) for group in communities}


def community_sources_map(communities, candidates):
    by_id = {candidate.get("concept_id"): candidate for candidate in candidates}
    return {
        full_people(group.get("people", [])): community_sources(group, by_id)
        for group in communities
    }


def overlap_key(uris):
    return full_people(uris)


def result_concepts(result):
    return dict_or_empty(dict_or_empty(result).get("enumeration")).get("concepts") or []


def result_candidates(result):
    return dict_or_empty(dict_or_empty(result).get("candidate_selection")).get("candidates") or []


def result_communities(result):
    return dict_or_empty(dict_or_empty(result).get("clustering_result")).get("communities") or []


def result_overlap(result):
    return dict_or_empty(dict_or_empty(result).get("clustering_result")).get("overlapping_members") or []
