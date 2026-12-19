"""研究入口共用的執行環境、設定、結果與清單內容。"""
import platform
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

from concept_pruning_context import display_path
from concept_pruning_groups import group_counts, group_record_counts

SCRIPT = "backend/experiments/run_apriori_pruning.py"
METHOD = (
    "one-round RCA scaled person context unpruned versus "
    "search-time pruned concept enumeration comparison"
)


@dataclass(frozen=True)
class RunMetadata:
    run_id: str
    created_at: str
    context: dict
    context_record: dict
    environment: dict
    command: str
    rerun_command: str
    source_record: dict | None = None
    script: str = SCRIPT


def environment_info():
    return {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "executable": sys.executable,
    }


def _argument(value):
    text = str(value)
    if any(character.isspace() or character in "/\\" for character in text):
        return f'"{text}"'
    return text


def _executable():
    return display_path(sys.executable)


def run_identity(run_id):
    now = datetime.now(timezone.utc)
    return (
        now.isoformat(),
        run_id or now.strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8],
    )


def build_command(script=SCRIPT):
    return f"{_argument(_executable())} {script}"


def context_command(context_path, script=SCRIPT):
    return (f"{build_command(script)} "
            f"--context {_argument(display_path(context_path))}")


def context_summary(context):
    matrix, distance = context["matrix"], context["distance"]
    return {
        "matrix_people": len(matrix["people"]),
        "matrix_columns": len(matrix["columns"]),
        "original_attribute_count": len(matrix["original_attributes"]["columns"]),
        "relation_attribute_count": len(matrix["relation_attributes"]),
        "distance_people": len(distance["people"]),
        "distance_matrix_size": len(distance["matrix"]),
    }


def distance_settings(distance):
    return {key: value for key, value in distance.items() if key != "matrix"}


def _execution_fields(meta):
    payload = {
        "run_id": meta.run_id,
        "created_at": meta.created_at,
        "script": meta.script,
        "method": METHOD,
        "command": meta.command,
        "rerun_command": meta.rerun_command,
        "environment": meta.environment,
        "source": meta.context["source"],
        "formal_e5_baseline": meta.context["formal_e5_baseline"],
        "settings": meta.context["settings"],
        "distance_settings": distance_settings(meta.context["distance"]),
    }
    if meta.source_record is not None:
        payload["source_record"] = meta.source_record
    return payload


def result_payload(meta, *, pipeline, acceptance, formal_comparison=None,
                   rerun_comparison=None, pruning_comparison=None):
    result = {
        **_execution_fields(meta),
        "context": meta.context_record,
        "context_summary": context_summary(meta.context),
        "enumeration": pipeline["enumeration"],
        "candidate_selection": pipeline["candidate_selection"],
        "clustering_result": pipeline["clustering_result"],
        "acceptance": acceptance,
    }
    if pruning_comparison is not None:
        result["pruning_comparison"] = pruning_comparison
    if formal_comparison is not None:
        result["formal_e5_comparison"] = formal_comparison
    benchmark = meta.context.get("benchmark")
    if isinstance(benchmark, dict):
        result["benchmark_selection"] = benchmark
    if rerun_comparison is not None:
        result["rerun_comparison"] = rerun_comparison
    return result


def settings_payload(meta, pruning_comparison=None):
    payload = {
        **_execution_fields(meta),
        "context_file": meta.context_record,
        "context_summary": context_summary(meta.context),
    }
    if pruning_comparison is not None:
        payload["pruning_comparison"] = {
            "shared": pruning_comparison.get("shared"),
            "settings": pruning_comparison.get("settings"),
            "passed": pruning_comparison.get("passed"),
        }
    return payload


def manifest_payload(meta, result):
    payload = {
        "run_id": meta.run_id,
        "created_at": meta.created_at,
        "script": meta.script,
        "command": meta.command,
        "rerun_command": meta.rerun_command,
        "environment": meta.environment,
        "context": meta.context_record,
        "settings": "settings.json",
        "result": "result.json",
        "meeting_summary": "meeting-summary.md",
        "formal_e5_baseline": result["formal_e5_baseline"],
        "acceptance_passed": result["acceptance"]["passed"],
    }
    if meta.source_record is not None:
        payload["source_record"] = meta.source_record
    selection = result.get("benchmark_selection")
    if isinstance(selection, dict):
        payload["benchmark_selection"] = {
            "selection_record": selection.get("selection_record"),
            "selected_key": selection.get("selected_key"),
            "selected_data_version": selection.get("selected_data_version"),
            "criteria": selection.get("criteria"),
            "metrics": selection.get("metrics"),
        }
    comparison = result.get("pruning_comparison")
    if isinstance(comparison, dict):
        groups = comparison.get("groups")
        payload["pruning_comparison"] = {
            "passed": comparison.get("passed") is True,
            "counts": group_counts(groups),
            "pruning_record_counts": group_record_counts(groups),
        }
    return payload
