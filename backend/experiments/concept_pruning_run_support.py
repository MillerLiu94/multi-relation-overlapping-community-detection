"""研究入口共用的執行環境、設定、結果與清單內容。"""
import platform
import sys
from pathlib import Path

from concept_pruning_context import display_path

SCRIPT = "backend/experiments/run_apriori_pruning.py"
METHOD = "one-round RCA scaled person context unpruned concept enumeration baseline"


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
    return f'"{text}"' if any(character.isspace() for character in text) else text


def rerun_command(context_path):
    executable = Path(sys.executable).as_posix()
    return (f"{_argument(executable)} {SCRIPT} "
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


def result_payload(*, run_id, created_at, context, context_record,
                   environment, command, rerun_command_text, pipeline,
                   acceptance, formal_comparison=None, rerun_comparison=None,
                   source_record=None):
    result = {
        "run_id": run_id,
        "created_at": created_at,
        "script": SCRIPT,
        "method": METHOD,
        "command": command,
        "rerun_command": rerun_command_text,
        "environment": environment,
        "context": context_record,
        "context_summary": context_summary(context),
        "source": context["source"],
        "formal_e5_baseline": context["formal_e5_baseline"],
        "settings": context["settings"],
        "distance_settings": distance_settings(context["distance"]),
        "enumeration": pipeline["enumeration"],
        "candidate_selection": pipeline["candidate_selection"],
        "clustering_result": pipeline["clustering_result"],
        "acceptance": acceptance,
    }
    if formal_comparison is not None:
        result["formal_e5_comparison"] = formal_comparison
    if rerun_comparison is not None:
        result["rerun_comparison"] = rerun_comparison
    if source_record is not None:
        result["source_record"] = source_record
    return result


def settings_payload(*, run_id, created_at, context, context_record,
                     environment, command, rerun_command_text,
                     source_record=None):
    payload = {
        "run_id": run_id,
        "created_at": created_at,
        "script": SCRIPT,
        "method": METHOD,
        "command": command,
        "rerun_command": rerun_command_text,
        "environment": environment,
        "context_file": context_record,
        "context_summary": context_summary(context),
        "source": context["source"],
        "formal_e5_baseline": context["formal_e5_baseline"],
        "settings": context["settings"],
        "distance_settings": distance_settings(context["distance"]),
    }
    if source_record is not None:
        payload["source_record"] = source_record
    return payload


def manifest_payload(*, result, context_record, environment, command,
                     rerun_command_text, source_record=None):
    payload = {
        "run_id": result["run_id"],
        "created_at": result["created_at"],
        "script": SCRIPT,
        "command": command,
        "rerun_command": rerun_command_text,
        "environment": environment,
        "context": context_record,
        "settings": "settings.json",
        "result": "result.json",
        "meeting_summary": "meeting-summary.md",
        "formal_e5_baseline": result["formal_e5_baseline"],
        "acceptance_passed": result["acceptance"]["passed"],
    }
    if source_record is not None:
        payload["source_record"] = source_record
    return payload
