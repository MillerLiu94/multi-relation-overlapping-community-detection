"""計時報告連回封存輸入、未剪枝結果與剪枝紀錄的驗收檢查。"""
from pathlib import Path

from _locations import ROOT
from concept_pruning_context import file_sha256
from experiment_common import dict_or_empty


def resolve_path(path_text):
    path = Path(path_text)
    return path if path.is_absolute() else ROOT / path


def path_record_valid(record):
    if not isinstance(record, dict):
        return False
    path_text, digest = record.get("path"), record.get("sha256")
    if not isinstance(path_text, str) or not path_text:
        return False
    if not isinstance(digest, str) or not digest:
        return False
    path = resolve_path(path_text)
    return path.is_file() and file_sha256(path) == digest


def reference_checks(result):
    references = dict_or_empty(result.get("references"))
    context_record = dict_or_empty(result.get("context"))
    context_reference = dict_or_empty(references.get("context"))
    versions = dict_or_empty(result.get("versions"))
    environment = dict_or_empty(result.get("environment"))
    command = result.get("rerun_command")
    return {
        "reference_context_matches_file": path_record_valid(
            references.get("context")),
        "reference_unpruned_result_matches_file": path_record_valid(
            references.get("unpruned_result")),
        "reference_pruning_records_matches_file": path_record_valid(
            references.get("pruning_records")),
        "context_record_matches_reference": (
            bool(context_record.get("sha256"))
            and context_record.get("sha256") == context_reference.get("sha256")),
        "enumerator_and_clustering_versions_recorded": all(
            isinstance(versions.get(field), str) and versions.get(field)
            for field in (
                "enumerator_version", "candidate_clustering_version",
                "candidate_clustering_rule", "clustering_algorithm_version")),
        "execution_environment_recorded": (
            bool(environment.get("python_version"))
            and bool(environment.get("platform"))),
        "rerun_command_recorded": (
            isinstance(command, str)
            and "run_apriori_pruning_timing.py" in command
            and "--context" in command),
    }
