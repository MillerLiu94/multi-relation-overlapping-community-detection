"""Section 7 計時量測測試共用的封存產物讀取工具。"""
import hashlib
import json
import sys
from pathlib import Path

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
from _locations import APRIORI_PRUNING_RUNS

REPO = Path(__file__).resolve().parents[2]
TIMING_SCRIPT = "backend/experiments/run_apriori_pruning_timing.py"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def resolve(path_text):
    path = Path(path_text)
    return path.resolve() if path.is_absolute() else (REPO / path).resolve()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def benchmark_run_dir():
    for manifest_path in APRIORI_PRUNING_RUNS.glob("*/manifest.json"):
        run_dir = manifest_path.parent
        if (run_dir / "selection.json").is_file():
            return run_dir
    raise AssertionError("找不到封存的較大合成計時脈絡執行。")
