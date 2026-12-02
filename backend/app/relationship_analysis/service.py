"""Build weighted and binary projections from the same validated relationship facts."""
import hashlib

from ..ontology.relationship_history import relationship_source
from ..ontology.shared_participation import RULE_VERSION
from ..ontology.rule_history import analysis_types_for, schema_for
from .catalog import ANALYSIS_STRATEGIES, RELATION_TYPES, STRATEGY_VERSION
from .sources import collect_sources
from .weights import load_weights


def _evidence_order(item):
    return tuple((fact["subject"]["id"], fact["predicate"], fact["object"]["id"])
                 for fact in item["facts"])


def analyze(store, dataset_id, data_version, weight_version, coverage_export=None,
            rule_version=None, strategy_version=None):
    selected_rule = rule_version or RULE_VERSION
    selected_strategy = strategy_version or STRATEGY_VERSION
    rule_types = set(analysis_types_for(selected_rule))
    if selected_strategy not in ANALYSIS_STRATEGIES:
        raise ValueError(f"不支援分析策略版本：{selected_strategy}")
    strategy_types = set(ANALYSIS_STRATEGIES[selected_strategy])
    missing = sorted(strategy_types - rule_types)
    if missing:
        raise ValueError(f"規則版本 {selected_rule} 無法支援策略 {selected_strategy} 的完整 R1–R4 分析（缺少 {', '.join(missing)}）。")
    weights = load_weights(store, weight_version)
    graph, metadata, versions = relationship_source(store, dataset_id, data_version)
    people, sources, generation, issues = collect_sources(graph, metadata, selected_rule)
    coverage = {
        "R1": "complete",
        "R2": "complete",
        "R3": generation["friends"],
        "R4": generation["blood"],
    }
    for kind in ("R3", "R4"):
        if coverage[kind] == "generated":
            coverage[kind] = "complete"
        elif coverage[kind] != "not_generated":
            coverage[kind] = "unknown"
    if coverage_export is not None:
        _replay_export(coverage_export, dataset_id, versions["data_version"])
        coverage = coverage_export["coverage"]
        issues = coverage_export["issues"]
    absence_interpretation = {
        kind: (0 if coverage[kind] == "complete" and not any(
            issue.get("affects") is None or kind in issue["affects"] for issue in issues
        ) else "unknown")
        for kind in RELATION_TYPES
    }
    if coverage_export is not None:
        absence_interpretation = coverage_export["absence_interpretation"]

    binary = {kind: [] for kind in RELATION_TYPES}
    relationships = []
    for (kind, pair), evidence in sorted(sources.items(), key=lambda item: (item[0][1], item[0][0])):
        binary[kind].append(list(pair))
        relationships.append({
            "people": [people[person] for person in pair],
            "type": kind,
            "weight": weights["weights"][kind],
            "evidence": sorted(evidence, key=_evidence_order),
        })
    incomplete_types = [kind for kind in RELATION_TYPES if absence_interpretation[kind] == "unknown"]
    generation_config = metadata.get("config")
    if not isinstance(generation_config, dict):
        generation_config = None
    return {
        **versions,
        "rule_version": selected_rule,
        "schema_version": hashlib.sha256(schema_for(selected_rule).encode("utf-8")).hexdigest(),
        "strategy_version": selected_strategy,
        "weight_profile": weights,
        "generation": {"scope": "dataset", "generator_version": metadata.get("generator_version"),
                       "seed": (generation_config or {}).get("seed"), "config": generation_config},
        "coverage_basis": {
            "scope": "snapshot", "data_version": versions["data_version"],
            "source": "matching_export" if coverage_export is not None else (
                "snapshot_metadata" if versions["snapshot_metadata_available"] else "unknown"),
            "metadata_available": versions["snapshot_metadata_available"],
        },
        "coverage": coverage,
        "absence_interpretation": absence_interpretation,
        "incomplete_types": incomplete_types,
        "complete": not incomplete_types and not issues,
        "issues": issues,
        "relation_types": {kind: {"label": label, "property": str(predicate)}
                           for kind, (label, predicate) in RELATION_TYPES.items()},
        "relationships": relationships,
        "binary_relations": {"people": list(people), "pairs": binary, "symmetric": True,
                             "absence_interpretation": absence_interpretation},
    }


def _replay_export(export, dataset_id, data_version):
    kinds = set(RELATION_TYPES)
    if export.get("dataset_id") != dataset_id or export.get("data_version") != data_version:
        raise ValueError("涵蓋匯出必須與指定資料集及資料版本相符。")
    coverage = export.get("coverage")
    absence = export.get("absence_interpretation")
    if (not isinstance(coverage, dict) or set(coverage) != kinds
            or any(value not in {"complete", "not_generated", "unknown"} for value in coverage.values())):
        raise ValueError("涵蓋匯出的 coverage 必須包含 R1–R4 的有效狀態。")
    if (not isinstance(absence, dict) or set(absence) != kinds
            or any(value not in {0, "unknown"} or isinstance(value, bool) for value in absence.values())):
        raise ValueError("涵蓋匯出的 absence_interpretation 必須包含 R1–R4 的有效判讀。")
    if not isinstance(export.get("issues"), list):
        raise ValueError("涵蓋匯出必須包含 issues 清單。")
