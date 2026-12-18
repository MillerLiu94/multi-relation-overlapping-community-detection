"""成員 URI 集合相同但別名或支持配對改變時的引擎對照驗收。"""
from .three_context_rounds_helpers import (
    SELECTION_FULL, names, run_rounds, three,
)


def test_same_member_candidate_reports_new_alias_and_support_pairs(three):
    snapshot, handoff = three
    result = run_rounds(
        snapshot, handoff, SELECTION_FULL, minimum_size=2, max_rounds=5)
    diff = result["round_comparison"]["candidates"]
    entry = next(
        item for item in diff["same_members"]
        if names(item["people"]) == ("P", "Q"))
    assert entry["members_same"] is True
    assert entry["evidence_changed"] is True
    assert entry["intent"]["changed"] is True
    assert entry["intent"]["added"]
    assert entry["source_aliases"]["changed"] is True
    assert entry["source_aliases"]["added"]
    changed = {
        alias_id: change
        for alias_id, change in entry["supporting_pairs_by_alias"].items()
        if change["changed"]
    }
    assert changed
    for alias_id in entry["source_aliases"]["added"]:
        assert alias_id in changed
        assert changed[alias_id]["added"]
        assert changed[alias_id]["round1_present"] is False
        assert changed[alias_id]["fixed_point_present"] is True
    assert diff["status"] == "changed"
    assert diff["status_label"] == "有差異"
    assert any(names(item["people"]) == ("P", "Q", "R")
               for item in diff["added"])
    assert any(names(item["people"]) == ("S", "T")
               for item in diff["added"])
    assert len(diff["same_members"]) == 1
