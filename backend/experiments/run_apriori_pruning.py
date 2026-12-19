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
from concept_pruning_comparison import build_pruning_comparison
from concept_pruning_context import (
    CONTEXT_FILENAME, context_record, file_sha256, load_context, path_record,
    read_json, save_context, write_json,
)
from concept_pruning_pipeline import run_groups
from concept_pruning_report import acceptance_checks, failed_checks
from concept_pruning_run_support import (
    RunMetadata, build_command, environment_info, manifest_payload,
    rerun_command, result_payload, settings_payload,
)
from concept_pruning_summary import meeting_summary


def _identity(run_id):
    now = datetime.now(timezone.utc)
    return now.isoformat(), run_id or now.strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]


def _write_artifacts(run_dir, result, meta):
    write_json(run_dir / "result.json", result)
    write_json(run_dir / "settings.json", settings_payload(
        meta, result.get("pruning_comparison")))
    (run_dir / "meeting-summary.md").write_text(
        meeting_summary(result), encoding="utf-8", newline="\n")
    write_json(run_dir / "manifest.json", manifest_payload(meta, result))
    return {
        "run_id": result["run_id"], "run_dir": str(run_dir), "result": result,
        "result_path": str(run_dir / "result.json"),
        "manifest_path": str(run_dir / "manifest.json"),
        "context_path": str(run_dir / CONTEXT_FILENAME),
    }


def _evaluate(archived, context_record, formal_record=None):
    groups = run_groups(archived)
    formal_comparison = None
    pruned_formal_comparison = None
    if formal_record is not None:
        formal_comparison = compare_formal_e5(groups["unpruned"], formal_record)
        pruned_formal_comparison = compare_formal_e5(
            groups["pruned"], formal_record,
            minimum_support=archived["distance"]["minimum_size"])
    pruning_comparison = build_pruning_comparison(
        archived, groups, context_record=context_record,
        formal_comparison=pruned_formal_comparison)
    return groups, pruning_comparison, formal_comparison


def run(output_root=None, run_id=None, source_root=None):
    root = Path(output_root) if output_root is not None else APRIORI_PRUNING_RUNS
    created_at, run_id = _identity(run_id)
    run_dir = root / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    context = build_section6_context(source_root)
    context_path = run_dir / CONTEXT_FILENAME
    save_context(context_path, context)
    archived = load_context(context_path)
    saved_context_record = context_record(context_path)
    groups, pruning_comparison, formal_comparison = _evaluate(
        archived, saved_context_record,
        formal_record=load_section6_formal_record(source_root))
    acceptance = acceptance_checks(
        archived, groups["unpruned"], formal_comparison=formal_comparison,
        pruning_comparison=pruning_comparison)
    if not acceptance["passed"]:
        raise AssertionError(
            f"apriori pruning baseline acceptance failed: {failed_checks(acceptance)}")
    meta = RunMetadata(
        run_id=run_id, created_at=created_at, context=archived,
        context_record=saved_context_record, environment=environment_info(),
        command=build_command(), rerun_command=rerun_command(context_path))
    result = result_payload(
        meta, pipeline=groups["unpruned"], acceptance=acceptance,
        formal_comparison=formal_comparison,
        pruning_comparison=pruning_comparison)
    return _write_artifacts(run_dir, result, meta)


def rerun(context_path, output_root=None, run_id=None):
    context_path = Path(context_path).resolve()
    if not context_path.is_file():
        raise FileNotFoundError(context_path)
    context_sha = path_record(context_path)["sha256"]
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
    archived_context_record = context_record(archived_context_path)
    groups, pruning_comparison, _ = _evaluate(
        archived, archived_context_record)
    rerun_comparison = (compare_rerun(
        source_result, groups["unpruned"],
        pruning_comparison=pruning_comparison)
        if source_result is not None else None)
    acceptance = acceptance_checks(
        archived, groups["unpruned"], rerun_comparison=rerun_comparison,
        pruning_comparison=pruning_comparison)
    if not acceptance["passed"]:
        raise AssertionError(
            f"apriori pruning rerun acceptance failed: {failed_checks(acceptance)}")
    source_record = None
    if source_result is not None:
        source_record = {
            "run_id": source_result.get("run_id") or source_dir.name,
            "result": path_record(source_result_path),
            "context": path_record(context_path),
        }
    command = rerun_command(context_path)
    rerun_text = rerun_command(archived_context_path)
    meta = RunMetadata(
        run_id=run_id, created_at=created_at, context=archived,
        context_record=archived_context_record, environment=environment_info(),
        command=command, rerun_command=rerun_text, source_record=source_record)
    result = result_payload(
        meta, pipeline=groups["unpruned"], acceptance=acceptance,
        rerun_comparison=rerun_comparison,
        pruning_comparison=pruning_comparison)
    return _write_artifacts(run_dir, result, meta)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="建立或從封存脈絡重跑六人未剪枝與剪枝研究對照。")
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
