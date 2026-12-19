"""實驗驅動腳本共用的檔案佈局與 import 前置。

六支腳本住在 backend/experiments/，但需要 import 上一層的 app 套件、讀寫
backend/tests 的 fixture，以及 data/experiments 下的正式成果。所有位置知識集中
在這裡，避免散落在各腳本的 parents[N] 與字串組裝。本模組在 import 時即完成
sys.path 設定，各腳本只要 `from _locations import ...` 即可。
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
FIXTURES = BACKEND / "tests" / "fixtures"

ARTIFACT_ROOT = ROOT / "data" / "experiments" / "overlapping-community-detection"
FORMAL_RUNS = ARTIFACT_ROOT / "formal-runs"
STAGE_COMPARISON_RUNS = ARTIFACT_ROOT / "stage-comparison" / "runs"
RCA_COMPARISON_ROOT = ROOT / "data" / "experiments" / "rca-research-comparisons"
CANDIDATE_SCOPE_RUNS = RCA_COMPARISON_ROOT / "candidate-scope-comparison" / "runs"
THREE_CONTEXT_RUNS = RCA_COMPARISON_ROOT / "three-context-rca" / "runs"
APRIORI_PRUNING_RUNS = RCA_COMPARISON_ROOT / "apriori-concept-pruning" / "runs"

if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))
