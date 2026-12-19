"""Compare verified weighted pairs across stages of one completed inference job."""
from .catalog import RELATION_TYPES
from .stage_evidence import STAGES
from .stage_source import InferenceStageSource
from .stage_weights import stage_response


def _valid_pairs(rows):
    pairs = {kind: set() for kind in RELATION_TYPES}
    for row in rows:
        pair = tuple(row["people"])
        for kind, relation in row["relationships"].items():
            if relation["counted"]:
                pairs[kind].add(pair)
    return pairs


def _validate(stages, person_ids):
    if len(set(stages)) != len(stages) or len(stages) < 2:
        raise ValueError("請選擇至少兩個不同的推理階段。")
    if any(stage not in STAGES for stage in stages):
        raise ValueError("推理階段只能選擇 S0、S1 或 S2。")
    if person_ids is not None and (len(person_ids) != 2 or len(set(person_ids)) != 2):
        raise ValueError("請指定此推理工作中的兩個不同人物 URI。")
    return [stage for stage in STAGES if stage in stages]


def _stage_summary(result, rows, selected_pair, include_pairs=False):
    pair = result["pairs"][0] if selected_pair and result["pairs"] else None
    result.pop("pairs")
    result["pair"] = pair
    if include_pairs:
        result["pairs"] = rows
    result["fact_state"] = "available"
    return result, _valid_pairs(rows)


def compare_stages(source, stages, person_ids=None, include_pairs=False):
    ordered = _validate(stages, person_ids)
    summaries, valid_by_stage = [], {}
    for stage in ordered:
        view = source.stage(stage)
        result = stage_response(source, stage, person_ids)
        summary, valid_by_stage[stage] = _stage_summary(
            result, view.weight_rows, person_ids is not None, include_pairs)
        summaries.append(summary)

    changes = []
    for previous, current in zip(ordered, ordered[1:]):
        relations = {}
        for kind in RELATION_TYPES:
            before, after = valid_by_stage[previous][kind], valid_by_stage[current][kind]
            relations[kind] = {
                "previous_pairs": len(before), "current_pairs": len(after),
                "added": len(after - before), "removed": len(before - after),
            }
        changes.append({"from_stage": previous, "to_stage": current,
                        "relationships": relations})

    first = summaries[0]
    return {
        "dataset_id": first["dataset_id"], "job_id": first["job_id"],
        "data_version": first["data_version"], "schema_id": first["schema_id"],
        "schema_version": first["schema_version"], "rule_version": first["rule_version"],
        "available_stages": first["available_stages"], "people": first["people"],
        "relation_types": first["relation_types"], "weight_profile": first["weight_profile"],
        "stages": summaries, "changes": changes,
    }


def stage_weight_comparison(store, dataset_id, job_id, stages, person_ids=None,
                            include_pairs=False):
    _validate(stages, person_ids)
    source = InferenceStageSource(store, dataset_id, job_id)
    return compare_stages(source, stages, person_ids, include_pairs)
