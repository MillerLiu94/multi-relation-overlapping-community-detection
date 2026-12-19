"""定位 RCA 輸入並從推理階段擷取版本化配對輸入。"""
import hashlib
import json

from ..ontology import inference_jobs
from .catalog import RELATION_TYPES
from .rca_input import issue_affects_type, source_analysis_versions
from .stage_evidence import STAGES
from .stage_pair_results import stage_pairs
from .stage_source import InferenceStageSource
from .stage_weights import stage_response

PAIR_VERSION_PREFIX = "pairs-v1-"


def inference_stage_provenance(dataset_id, job_id, job, stage):
    return {
        "job_id": job_id, "stage": stage, "status": "completed",
        "dataset_id": dataset_id, "data_version": job["data_version"],
        "schema_id": job.get("schema_id"), "schema_version": job.get("schema_version"),
        "rule_version": job.get("rule_version"), "mode": job.get("mode"),
    }


def load_inference_stage_input(store, dataset_id, job_id, stage):
    if not isinstance(job_id, str) or not job_id or stage not in STAGES:
        raise ValueError("請提供完整的推理工作識別碼與來源階段（S0–S2）。")
    job = inference_jobs.read_job(store, dataset_id, job_id)
    if job.get("status") != "completed":
        raise ValueError("推理工作尚未完成，無法作為正式 E5 輸入。")
    source = InferenceStageSource(store, dataset_id, job_id, job=job)
    view = source.stage(stage)
    summary = stage_response(source, stage)
    people = source.person_ids
    _, missing, pairs = stage_pairs(
        people, view.weight_rows, summary["coverage"], summary["issues"],
        summary["weight_profile"]["weights"])
    coverage = {kind: summary["coverage"].get(kind) for kind in RELATION_TYPES}
    issues = summary["issues"]
    missing_kinds = {row["type"] for row in missing}
    absence = {
        kind: 0 if coverage[kind] == "complete" and kind not in missing_kinds
        and not any(issue_affects_type(issue, kind) for issue in issues) else "unknown"
        for kind in RELATION_TYPES
    }
    provenance = inference_stage_provenance(dataset_id, job_id, job, stage)
    export = {
        "format_version": 1, "dataset_id": dataset_id, "data_version": job["data_version"],
        "coverage": coverage, "absence_interpretation": absence, "issues": issues,
        "source_analysis": {
            "rule_version": job.get("rule_version"),
            "strategy_version": None,
            "schema_version": job.get("schema_version"),
        },
        "inference_source": provenance,
        "binary_relations": {
            "people": people, "pairs": pairs, "symmetric": True,
            "absence_interpretation": absence,
        },
    }
    return export, provenance


def resolve_stage_input(store, dataset_id, job_id, stage, data_version):
    if not job_id and not stage:
        return None, None, data_version
    export, provenance = load_inference_stage_input(store, dataset_id, job_id, stage)
    if data_version is None:
        data_version = provenance["data_version"]
    if data_version != provenance["data_version"]:
        raise ValueError("指定的資料版本與推理工作的 RDF 快照不一致。")
    return export, provenance, data_version


def _source_analysis(export, provenance):
    if isinstance(provenance, dict):
        return provenance
    source = export.get("source_analysis")
    if isinstance(source, dict):
        return source
    return source_analysis_versions(export)


def pair_version(export, provenance=None):
    binary = export.get("binary_relations")
    binary = binary if isinstance(binary, dict) else {}
    pairs = binary.get("pairs") if isinstance(binary.get("pairs"), dict) else {}
    absence = export.get("absence_interpretation")
    if not isinstance(absence, dict):
        absence = binary.get("absence_interpretation")
    source = _source_analysis(export, provenance)
    canonical = {
        "dataset_id": export.get("dataset_id"),
        "data_version": export.get("data_version"),
        "coverage": export.get("coverage"),
        "absence_interpretation": absence,
        "issues": export.get("issues", []),
        "source": source,
        "people": sorted(set(binary.get("people", []))),
        "pairs": {kind: sorted({tuple(sorted(pair)) for pair in pairs.get(kind, [])})
                  for kind in sorted(set(pairs) | set(RELATION_TYPES))},
    }
    encoded = json.dumps(canonical, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return PAIR_VERSION_PREFIX + hashlib.sha256(encoded).hexdigest()


def apply_stage_analysis(analysis, export, provenance):
    return {
        **analysis,
        "binary_relations": export["binary_relations"],
        "coverage": export["coverage"],
        "absence_interpretation": export["absence_interpretation"],
        "issues": export["issues"],
        "inference_source": provenance,
        "pair_version": pair_version(export, provenance),
    }


def rca_provenance_fields(initial_id, initial_concepts, version, export,
                          input_source, provenance=None):
    identifier = pair_version(export, provenance)
    source = _source_analysis(export, provenance)
    return {
        "initial_lattice": {
            "id": initial_id, "data_version": version,
            "concept_count": len(initial_concepts),
        },
        "initial_lattice_version": version,
        "pair_version": identifier,
        "pair_input": {
            "version": identifier,
            "dataset_id": export.get("dataset_id"),
            "data_version": version,
            "input_source": input_source,
            "source_analysis": source,
            "coverage": export.get("coverage"),
        },
        "inference_job_id": provenance["job_id"] if provenance else None,
        "source_stage": provenance["stage"] if provenance else None,
        "inference_source": provenance,
        "rdf_snapshot": {"data_version": version},
    }
