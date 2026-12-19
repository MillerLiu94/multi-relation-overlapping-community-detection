"""建立及重跑 Section 7 六人未剪枝研究基準。"""
import argparse
import shutil
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from _locations import APRIORI_PRUNING_RUNS
from concept_pruning_archive import (
    build_section6_context, load_section6_formal_record,
)
from concept_pruning_compare import compare_formal_e5, compare_rerun
from concept_pruning_context import (
    CONTEXT_FILENAME, display_path, file_sha256, load_context, read_json,
    save_context, write_json,
)
from concept_pruning_pipeline import run_pipeline
from concept_pruning_report import acceptance_checks, failed_checks
from concept_pruning_run_support import (
    SCRIPT, environment_info, manifest_payload, rerun_command,
    result_payload, settings_payload,
)
from concept_pruning_summary import meeting_summary


def _identity(run_id):
    now = datetime.now(timezone.utc)
    return now.isoformat(), run_id or now.strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]


def _write_artifacts(run_dir, result, context, *, context_record,
                     environment, command, rerun_text, source_record=None):
    write_json(run_dir / "result.json", result)
    write_json(
        run_dir / "settings.json",
        settings_payload(
            run_id=result["run_id"], created_at=result["created_at"],
            context=context, context_record=context_record,
            environment=environment, command=command,
            rerun_command_text=rerun_text, source_record=source_record))
    (run_dir / "meeting-summary.md").write_text(
        meeting_summary(result), encoding="utf-8", newline="\n")
    write_json(
        run_dir / "manifest.json",
        manifest_payload(
            result=result, context_record=context_record,
            environment=environment, command=command,
            rerun_command_text=rerun_text, source_record=source_record))
    return {
        "run_id": result["run_id"], "run_dir": str(run_dir), "result": result,
        "result_path": str(run_dir / "result.json"),
        "manifest_path": str(run_dir / "manifest.json"),
        "context_path": str(run_dir / CONTEXT_FILENAME),
    }


def run(output_root=None, run_id=None, source_root=None):
    root = Path(output_root) if output_root is not None else APRIORI_PRUNING_RUNS
    created_at, run_id = _identity(run_id)
    run_dir = root / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    context = build_section6_context(source_root)
    context_path = run_dir / CONTEXT_FILENAME
    save_context(context_path, context)
    archived = load_context(context_path)
    context_record = {
        "path": CONTEXT_FILENAME, "sha256": file_sha256(context_path),
    }
    pipeline = run_pipeline(archived)
    formal_comparison = compare_formal_e5(
        pipeline, load_section6_formal_record(source_root))
    acceptance = acceptance_checks(
        archived, pipeline, formal_comparison=formal_comparison)
    if not acceptance["passed"]:
        raise AssertionError(
            f"apriori pruning baseline acceptance failed: {failed_checks(acceptance)}")
    environment = environment_info()
    command = f"python {SCRIPT}"
    rerun_text = rerun_command(context_path)
    result = result_payload(
        run_id=run_id, created_at=created_at, context=archived,
        context_record=context_record, environment=environment,
        command=command, rerun_command_text=rerun_text, pipeline=pipeline,
        acceptance=acceptance, formal_comparison=formal_comparison)
    return _write_artifacts(
        run_dir, result, archived, context_record=context_record,
        environment=environment, command=command, rerun_text=rerun_text)


def rerun(context_path, output_root=None, run_id=None):
    context_path = Path(context_path).resolve()
    if not context_path.is_file():
        raise FileNotFoundError(context_path)
    context_sha = file_sha256(context_path)
    context = load_context(context_path)
    source_dir = context_path.parent
    source_result_path = source_dir / "result.json"
    source_result = (read_json(source_result_path)
                     if source_result_path.is_file() else None)
    if output_root is not None:
        root = Path(output_root)
    elif source_result is not None:
        root = source_dir.parent
    else:
        root = APRIORI_PRUNING_RUNS
    created_at, run_id = _identity(run_id)
    run_dir = root / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    archived_context_path = run_dir / CONTEXT_FILENAME
    shutil.copyfile(context_path, archived_context_path)
    if file_sha256(archived_context_path) != context_sha:
        raise ValueError("複製封存脈絡後雜湊不一致。")
    archived = load_context(archived_context_path)
    pipeline = run_pipeline(archived)
    rerun_comparison = (compare_rerun(source_result, pipeline)
                        if source_result is not None else None)
    acceptance = acceptance_checks(
        archived, pipeline, rerun_comparison=rerun_comparison)
    if not acceptance["passed"]:
        raise AssertionError(
            f"apriori pruning rerun acceptance failed: {failed_checks(acceptance)}")
    source_record = None
    if source_result is not None:
        source_record = {
            "run_id": source_result.get("run_id") or source_dir.name,
            "result": {
                "path": display_path(source_result_path),
                "sha256": file_sha256(source_result_path),
            },
            "context": {"path": display_path(context_path), "sha256": context_sha},
        }
    environment = environment_info()
    command = rerun_command(context_path)
    rerun_text = rerun_command(archived_context_path)
    context_record = {
        "path": CONTEXT_FILENAME, "sha256": file_sha256(archived_context_path),
    }
    result = result_payload(
        run_id=run_id, created_at=created_at, context=archived,
        context_record=context_record, environment=environment,
        command=command, rerun_command_text=rerun_text, pipeline=pipeline,
        acceptance=acceptance, rerun_comparison=rerun_comparison,
        source_record=source_record)
    return _write_artifacts(
        run_dir, result, archived, context_record=context_record,
        environment=environment, command=command, rerun_text=rerun_text,
        source_record=source_record)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="建立或從封存脈絡重跑六人未剪枝研究基準。")
    parser.add_argument(
        "--context", help="封存的縮放後脈絡 context.json；省略時由正式 E5 基準建立")
    parser.add_argument("--output-root")
    parser.add_argument("--run-id")
    args = parser.parse_args(argv)
    if args.context:
        info = rerun(args.context, output_root=args.output_root, run_id=args.run_id)
    else:
        info = run(output_root=args.output_root, run_id=args.run_id)
    print(Path(info["manifest_path"]))


if __name__ == "__main__":
    main()
