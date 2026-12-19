"""封閉概念列舉器開關剪枝的門檻與紀錄行為。"""
import sys
from pathlib import Path

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
from concept_enumeration import run_enumeration
from experiment_common import short_tuple


PEOPLE = [f"https://example.org/p/{name}" for name in "ABCD"]
COLUMNS = ["x", "y", "z"]
# A、B、C 共有 x 與 y（支持度 3）；D 只有 z（支持度 1）；沒有屬性涵蓋全體。
VALUES = [
    [1, 1, 0],
    [1, 1, 0],
    [1, 1, 0],
    [0, 0, 1],
]


def _extents(result):
    return {short_tuple(row["extent"]) for row in result["concepts"]}


def test_pruning_retains_concept_at_exact_threshold_and_stops_low_support():
    result = run_enumeration(
        PEOPLE, COLUMNS, VALUES, minimum_support=3)
    assert result["pruning_enabled"] is True
    assert result["minimum_support"] == 3
    assert result["enumerator_version"] == "close-by-one-v1"
    assert _extents(result) == {
        ("A", "B", "C"),
        ("A", "B", "C", "D"),
    }
    assert result["counts"]["retained_concepts"] == len(result["concepts"])
    assert result["counts"]["pruned_branches"] == len(result["pruning_records"])
    assert (
        result["counts"]["visited_branches"]
        == result["counts"]["retained_concepts"]
        + result["counts"]["pruned_branches"]
    )
    assert result["pruning_records"]
    for record in result["pruning_records"]:
        assert record["threshold"] == 3
        assert record["support"] < 3
        assert set(record["extent"]) <= set(PEOPLE)


def test_enumeration_without_pruning_keeps_low_support_concepts_and_no_records():
    result = run_enumeration(PEOPLE, COLUMNS, VALUES)
    assert result["pruning_enabled"] is False
    assert result["minimum_support"] is None
    assert ("D",) in _extents(result)
    assert () in _extents(result)
    assert result["pruning_records"] == []
    assert result["counts"]["pruned_branches"] == 0
    assert result["counts"]["visited_branches"] == len(result["concepts"])
