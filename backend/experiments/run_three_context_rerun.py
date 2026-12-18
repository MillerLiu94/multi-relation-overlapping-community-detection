"""依原紀錄提高三類別 RCA 輪數上限，從第 0 輪重跑並另存紀錄。"""
import argparse
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from _locations import THREE_CONTEXT_RUNS
import run_three_context_snapshot as snapshot_script
from three_context_case_specs import LIMIT_FOUR_CASE
from three_context_rerun_run import SCRIPT, rerun_record

RERUN_MAX_ROUNDS = 5


def run(output_root=None, run_id=None):
    root = Path(output_root) if output_root is not None else THREE_CONTEXT_RUNS
    now = datetime.now(timezone.utc)
    base_id = run_id or now.strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]
    source = snapshot_script.run(output_root=root, run_id=f"{base_id}-source")
    info = rerun_record(
        source["run_dir"], LIMIT_FOUR_CASE, RERUN_MAX_ROUNDS,
        output_root=root, run_id=base_id,
        expected_fixed_point_round=RERUN_MAX_ROUNDS,
        expected_candidate_names=("P", "Q", "R"))
    info["source_run_id"] = source["run_id"]
    info["source_run_dir"] = source["run_dir"]
    info["source_result_path"] = source["result_path"]
    info["source_manifest_path"] = source["manifest_path"]
    return info


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="依未達固定點的三類別 RCA 紀錄提高輪數上限重跑。")
    parser.add_argument(
        "source_run", nargs="?",
        help="原執行紀錄目錄；省略時先執行四輪上限案例再提高到五輪重跑。")
    parser.add_argument("--case", default=LIMIT_FOUR_CASE)
    parser.add_argument("--max-rounds", type=int, default=RERUN_MAX_ROUNDS)
    parser.add_argument("--output-root")
    args = parser.parse_args(argv)
    if args.source_run:
        info = rerun_record(
            args.source_run, args.case, args.max_rounds,
            output_root=args.output_root)
    else:
        info = run(output_root=args.output_root)
    print(Path(info["manifest_path"]))


if __name__ == "__main__":
    main()
