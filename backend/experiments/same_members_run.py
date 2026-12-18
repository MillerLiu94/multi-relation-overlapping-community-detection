"""準備同成員證據變化案例的快照、交接與輸入紀錄。"""
import hashlib

from same_members_cases import (
    IDENTIFIER, build_same_members_handoff, write_same_members_inputs,
)
from three_context_run_support import file_record, write_json


def prepare_same_members(inputs_dir, run_dir, load_snapshot):
    turtle, metadata = write_same_members_inputs(inputs_dir, IDENTIFIER)
    data_version = hashlib.sha256(turtle.read_bytes()).hexdigest()
    snapshot = load_snapshot(
        turtle, metadata, IDENTIFIER, data_version, run_dir)
    handoff = build_same_members_handoff(snapshot["objects"])
    handoff_path = inputs_dir / f"handoff-{IDENTIFIER}-sparse.json"
    write_json(handoff_path, handoff)
    inputs = {
        "turtle": file_record(turtle, run_dir),
        "metadata": file_record(metadata, run_dir),
        "handoff": file_record(handoff_path, run_dir),
    }
    return snapshot, handoff, IDENTIFIER, data_version, inputs
