"""選定較大合成資料、封存一輪 RCA 縮放脈絡並建立未剪枝基準。"""
import argparse
from pathlib import Path

from _locations import APRIORI_PRUNING_RUNS
from concept_pruning_benchmark_cases import (
    BENCHMARK_SCRIPT, CANDIDATE_SPECS, DATASET_ID, SELECTION_VERSION,
    build_selection_payload,
)
from concept_pruning_benchmark_rca import (
    evaluate_candidate, run_formal_e5, write_dataset_files,
)
from concept_pruning_context import (
    CONTEXT_FILENAME, context_record, load_context,
    path_record, save_context, write_json,
)
from concept_pruning_record_context import context_from_record
from concept_pruning_report import acceptance_checks, failed_checks
from concept_pruning_run_support import (
    RunMetadata, build_command, context_command, environment_info,
    result_payload, run_identity,
)
import run_apriori_pruning as pruning_entry

SCRIPT = BENCHMARK_SCRIPT


def _baseline_reference(run_id, record, record_path, inputs_dir, selection_path):
    return {
        "benchmark_run_id": run_id,
        "formal_e5_run_id": record["id"],
        "e4_run_id": record["e4_run_id"],
        "parent_run_id": record.get("parent_run_id"),
        "dataset_id": DATASET_ID,
        "data_version": record["config"]["data_version"],
        "comparison_kind": record.get("comparison_kind"),
        "formal_e5": record.get("formal_e5"),
        "record": path_record(record_path),
        "source_turtle": path_record(inputs_dir / f"{DATASET_ID}.ttl"),
        "source_metadata": path_record(inputs_dir / f"{DATASET_ID}.json"),
        "selection": path_record(selection_path),
    }


def _benchmark_context_metadata(selection, selection_path):
    selected = selection["selected"]
    return {
        "selection_version": SELECTION_VERSION,
        "selection_record": path_record(selection_path),
        "selected_key": selected["key"],
        "selected_data_version": selected["data_version"],
        "criteria": selection["criteria"],
        "metrics": selected["metrics"],
        "config": selected["config"],
        "selected_before_baseline": True,
        "selected_before_timing": selection["selected_before_timing"],
    }


def run(output_root=None, run_id=None):
    root = Path(output_root) if output_root is not None else APRIORI_PRUNING_RUNS
    created_at, run_id = run_identity(run_id)
    run_dir = root / run_id
    run_dir.mkdir(parents=True, exist_ok=False)

    evaluated = [evaluate_candidate(spec) for spec in CANDIDATE_SPECS]
    selection = build_selection_payload(run_id, created_at, evaluated)
    selection_path = run_dir / "selection.json"
    write_json(selection_path, selection)

    selected_key = selection["selected"]["key"]
    chosen = next(
        item for item in evaluated if item["entry"]["key"] == selected_key)
    inputs_dir = run_dir / "inputs"
    turtle_path, _ = write_dataset_files(
        inputs_dir, DATASET_ID, chosen["turtle_bytes"], chosen["metadata"])
    if path_record(turtle_path)["sha256"] != selection["selected"]["data_version"]:
        raise ValueError("封存合成資料版本與選定版本不一致。")

    ran = run_formal_e5(inputs_dir, DATASET_ID, run_dir / "records")
    record, record_path = ran["record"], ran["record_path"]
    if record["config"]["data_version"] != selection["selected"]["data_version"]:
        raise ValueError("一輪 RCA 使用的資料版本與選定版本不一致。")
    baseline = _baseline_reference(
        run_id, record, record_path, inputs_dir, selection_path)
    context = context_from_record(record, chosen["turtle_bytes"], baseline)
    context["benchmark"] = _benchmark_context_metadata(
        selection, selection_path)
    context_path = run_dir / CONTEXT_FILENAME
    save_context(context_path, context)
    archived = load_context(context_path)
    saved_context_record = context_record(context_path)

    groups, pruning_comparison, formal_comparison = (
        pruning_entry.evaluate_archived_context(
            archived, saved_context_record, formal_record=record))
    acceptance = acceptance_checks(
        archived, groups["unpruned"], formal_comparison=formal_comparison,
        pruning_comparison=pruning_comparison)
    if not acceptance["passed"]:
        raise AssertionError(
            "apriori pruning benchmark acceptance failed: "
            + str(failed_checks(acceptance)))

    meta = RunMetadata(
        run_id=run_id, created_at=created_at, context=archived,
        context_record=saved_context_record, environment=environment_info(),
        command=build_command(SCRIPT),
        rerun_command=context_command(context_path), script=SCRIPT)
    result = result_payload(
        meta, pipeline=groups["unpruned"], acceptance=acceptance,
        formal_comparison=formal_comparison,
        pruning_comparison=pruning_comparison)
    info = pruning_entry.write_artifacts(run_dir, result, meta)
    info["selection_path"] = str(selection_path)
    return info


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="選定並封存較大合成計時脈絡，建立未剪枝研究基準。")
    parser.add_argument("--output-root")
    parser.add_argument("--run-id")
    args = parser.parse_args(argv)
    info = run(output_root=args.output_root, run_id=args.run_id)
    print(Path(info["manifest_path"]))


if __name__ == "__main__":
    main()
