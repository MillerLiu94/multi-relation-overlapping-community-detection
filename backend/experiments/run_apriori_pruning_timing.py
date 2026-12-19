"""執行較大合成脈絡的 10 對交替計時量測，並從封存輸入重跑。"""
import argparse
import shutil
from pathlib import Path

from _locations import APRIORI_PRUNING_RUNS
from concept_pruning_compare import compare_rerun
from concept_pruning_comparison import build_pruning_comparison
from concept_pruning_context import (
    CONTEXT_FILENAME, context_record, file_sha256, load_context, path_record,
    write_json,
)
from concept_pruning_pipeline import run_groups, stage_inputs
from concept_pruning_report import failed_checks
from concept_pruning_run_support import (
    context_command, environment_info, run_identity,
)
from concept_pruning_timing_acceptance import timing_acceptance_checks
from concept_pruning_timing_inputs import (
    is_timing_result, load_source_and_baseline, pruning_records_payload,
    rerun_comparison,
)
from concept_pruning_timing_measure import PAIR_COUNT, run_pairs, run_warmup
from concept_pruning_timing_report import (
    TIMING_SCRIPT, TimingMetadata, manifest_payload, result_payload,
    settings_payload,
)
from concept_pruning_timing_stats import (
    DURATION_STAGES, paired_differences, summarize_pairs,
)
from concept_pruning_timing_summary import meeting_summary

SCRIPT = TIMING_SCRIPT
PRUNING_RECORDS_FILENAME = "pruning-records.json"


def _measurement(context, prepared):
    warmup = run_warmup(context, prepared)
    pairs = run_pairs(context, prepared, pair_count=PAIR_COUNT)
    return {
        "stages": list(DURATION_STAGES),
        "warmup": warmup,
        "pairs": pairs,
        "paired_differences": paired_differences(pairs),
        "summary": summarize_pairs(pairs),
    }


def _artifact_references(archived_context_path, baseline_path,
                         pruning_records_path):
    return {
        "context": path_record(archived_context_path),
        "unpruned_result": path_record(baseline_path),
        "pruning_records": path_record(pruning_records_path),
    }


def _source_record(source_result, source_dir, context_path):
    source_result_path = source_dir / "result.json"
    return {
        "run_id": source_result.get("run_id") or source_dir.name,
        "result": path_record(source_result_path),
        "context": path_record(context_path),
    }


def run(context_path, output_root=None, run_id=None,
        baseline_result_path=None):
    context_path = Path(context_path).resolve()
    if not context_path.is_file():
        raise FileNotFoundError(context_path)
    context_sha = file_sha256(context_path)
    source_result, baseline_result, baseline_path = load_source_and_baseline(
        context_path, baseline_result_path)
    source_dir = context_path.parent
    if output_root is not None:
        root = Path(output_root)
    elif source_result is not None:
        root = source_dir.parent
    else:
        root = APRIORI_PRUNING_RUNS
    created_at, run_id = run_identity(run_id)
    run_dir = root / run_id
    run_dir.mkdir(parents=True, exist_ok=False)

    archived_context_path = run_dir / CONTEXT_FILENAME
    shutil.copyfile(context_path, archived_context_path)
    if file_sha256(archived_context_path) != context_sha:
        raise ValueError("複製封存脈絡後雜湊不一致。")
    context = load_context(archived_context_path)
    archived_context_record = context_record(archived_context_path)
    prepared = stage_inputs(context)
    measurement = _measurement(context, prepared)

    verified_groups = run_groups(context)
    verification_pruning = build_pruning_comparison(
        context, verified_groups, context_record=archived_context_record)
    baseline_comparison = compare_rerun(
        baseline_result, verified_groups["unpruned"],
        pruning_comparison=verification_pruning)
    pruning_records_path = run_dir / PRUNING_RECORDS_FILENAME
    write_json(pruning_records_path, pruning_records_payload(
        run_id, context, verified_groups))
    references = _artifact_references(
        archived_context_path, baseline_path, pruning_records_path)
    verification = {
        "pruning_comparison": verification_pruning,
        "baseline_comparison": baseline_comparison,
    }

    source_record = None
    comparison = None
    if is_timing_result(source_result):
        source_record = _source_record(
            source_result, source_dir, context_path)
        comparison = rerun_comparison(
            source_result, verified_groups, archived_context_record,
            references, measurement)

    meta = TimingMetadata(
        run_id=run_id,
        created_at=created_at,
        context=context,
        context_record=archived_context_record,
        environment=environment_info(),
        command=context_command(context_path, TIMING_SCRIPT),
        rerun_command=context_command(archived_context_path, TIMING_SCRIPT),
    )
    result = result_payload(
        meta, measurement=measurement, verification=verification,
        references=references, acceptance={"checks": {}, "passed": False},
        source_record=source_record, rerun_comparison=comparison)
    acceptance = timing_acceptance_checks(context, result)
    if not acceptance["passed"]:
        raise AssertionError(
            "apriori pruning timing acceptance failed: "
            + str(failed_checks(acceptance)))
    result["acceptance"] = acceptance

    write_json(run_dir / "result.json", result)
    write_json(run_dir / "settings.json", settings_payload(meta, result))
    (run_dir / "meeting-summary.md").write_text(
        meeting_summary(result, run_dir=run_dir), encoding="utf-8",
        newline="\n")
    write_json(run_dir / "manifest.json", manifest_payload(result))
    return {
        "run_id": run_id,
        "run_dir": str(run_dir),
        "result": result,
        "result_path": str(run_dir / "result.json"),
        "manifest_path": str(run_dir / "manifest.json"),
        "context_path": str(archived_context_path),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="執行較大合成脈絡的 10 對交替計時量測或從封存輸入重跑。")
    parser.add_argument(
        "--context", required=True,
        help="封存的縮放後脈絡 context.json")
    parser.add_argument(
        "--baseline-result", help="可選的未剪枝基準結果 result.json")
    parser.add_argument("--output-root")
    parser.add_argument("--run-id")
    args = parser.parse_args(argv)
    info = run(
        args.context, output_root=args.output_root, run_id=args.run_id,
        baseline_result_path=args.baseline_result)
    print(Path(info["manifest_path"]))


if __name__ == "__main__":
    main()
