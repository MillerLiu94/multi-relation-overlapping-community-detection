"""三類別研究腳本的輸入、設定、結果與會議摘要保存契約。"""
import hashlib
import json
import sys
from copy import deepcopy
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import run_three_context_snapshot as script
from three_context_cases import SELECTION_FULL, build_graph, build_handoff
from three_context_summary import meeting_summary
from app.relationship_analysis.multi_context import build_snapshot, run_first_round


@pytest.fixture(scope="module")
def saved_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("three-context-artifacts")
    info = script.run(output_root=root, run_id="three-context-artifact-run")
    return Path(info["run_dir"]), info


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_run_saves_inputs_settings_result_summary_and_manifest(saved_run):
    run_dir, info = saved_run
    manifest = _read(run_dir / "manifest.json")
    settings = _read(run_dir / "settings.json")
    result = _read(run_dir / "result.json")
    assert manifest["run_id"] == result["run_id"] == "three-context-artifact-run"
    assert manifest["settings"] == "settings.json"
    assert manifest["result"] == "result.json"
    assert manifest["meeting_summary"] == "meeting-summary.md"
    assert manifest["acceptance_passed"] is True
    assert result["acceptance"]["passed"] is True
    assert Path(info["result_path"]) == run_dir / "result.json"
    assert settings["rules"]["candidate_label"] == "一輪對照候選"

    sparse = result["cases"]["threeContextSparse"]
    dense = result["cases"]["threeContextDense"]
    assert dense["result"] == sparse["result"]
    sparse_handoff = _read(run_dir / sparse["inputs"]["handoff"]["path"])
    dense_handoff = _read(run_dir / dense["inputs"]["handoff"]["path"])
    assert "pairs" in sparse_handoff["relations"]["enrollment"]["forward"]
    assert "entries" in dense_handoff["relations"]["enrollment"]["forward"]

    for key, case in result["cases"].items():
        for kind in ("turtle", "metadata", "handoff"):
            record = case["inputs"][kind]
            path = run_dir / record["path"]
            assert path.is_file()
            assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]
        turtle = run_dir / case["inputs"]["turtle"]["path"]
        assert hashlib.sha256(turtle.read_bytes()).hexdigest() == case["data_version"]
        actual = settings["cases"][key]
        assert actual["selection"] == case["selection"]
        assert actual["inputs"] == case["inputs"]
        assert actual["minimum_size"] == 3
        assert actual["selected_directions"] == case["result"]["selected_directions"]
        assert actual["pair_versions"] == case["result"]["pair_versions"]
        assert actual["status"] == case["result"]["status"]
        assert actual["initial_lattices"] == {
            category: {"id": lattice["id"], "version": lattice["version"]}
            for category, lattice in case["result"]["initial_lattices"].items()}
        assert manifest["cases"][key]["status"] == case["result"]["status"]

    incomplete_case = result["cases"]["threeContextIncomplete"]
    incomplete = incomplete_case["result"]
    incomplete_handoff = _read(
        run_dir / incomplete_case["inputs"]["handoff"]["path"])
    assert incomplete_handoff["relations"]["membership"]["reverse"]["coverage"] == "unknown"
    assert incomplete["status"] == "input_incomplete"
    assert incomplete["status_label"] == "輸入不完整"
    assert incomplete["round1"] is None
    assert incomplete["diagnostics"]["insufficient_directions"]
    assert settings["cases"]["threeContextIncomplete"]["status_label"] == "輸入不完整"

    summary = (run_dir / "meeting-summary.md").read_text(encoding="utf-8")
    for text in ("三類別", "第 1 輪", "P／Q", "一輪對照候選", "輸入不完整",
                 "稀疏交接", "完整判讀", "membership"):
        assert text in summary


def test_saved_provenance_identifies_snapshot_and_metadata(saved_run):
    _, info = saved_run
    cases = info["result"]["cases"]
    for case in cases.values():
        source = case["result"]["inference_source"]
        assert source["rdf_snapshot"]["sha256"] == case["data_version"]
        assert source["dataset_metadata"]["sha256"] == case["inputs"]["metadata"]["sha256"]
        assert source["dataset_metadata"]["generator_version"] == "1.6.0"
        assert source["dataset_metadata"]["generation_status"] == {
            "friends": "not_generated", "blood": "not_generated"}


def test_summary_reports_actual_nonempty_candidates(saved_run):
    _, info = saved_run
    result = deepcopy(info["result"])
    graph = build_graph()
    data = graph.serialize(format="turtle").encode("utf-8")
    snapshot = build_snapshot(
        graph, "threeContextRca", hashlib.sha256(data).hexdigest())
    round_result = run_first_round(
        snapshot, build_handoff(snapshot["objects"], "sparse"),
        SELECTION_FULL, minimum_size=2)
    result["cases"]["threeContextSparse"]["result"] = round_result
    result["cases"]["threeContextSparse"]["minimum_size"] = 2
    summary = meeting_summary(result)
    assert "- 第 1 輪候選：P／Q（一輪對照候選 1 個）" in summary
    assert "第 1 輪候選：空" not in summary


def test_each_execution_writes_an_independent_run_directory(tmp_path):
    first = script.run(output_root=tmp_path)
    second = script.run(output_root=tmp_path)
    assert first["run_id"] != second["run_id"]
    first_dir, second_dir = Path(first["run_dir"]), Path(second["run_dir"])
    assert first_dir.is_dir() and second_dir.is_dir() and first_dir != second_dir
    first_result = _read(first_dir / "result.json")
    second_result = _read(second_dir / "result.json")
    assert first_result["run_id"] == first["run_id"]
    assert second_result["run_id"] == second["run_id"]
    assert first_result["acceptance"]["passed"] is True
    assert second_result["acceptance"]["passed"] is True
    assert _read(first_dir / "settings.json")["run_id"] == first["run_id"]
    assert _read(second_dir / "settings.json")["run_id"] == second["run_id"]
    for run_dir in (first_dir, second_dir):
        assert (run_dir / "inputs" / "threeContextRca.ttl").is_file()
        assert (run_dir / "inputs" / "handoff-sparse.json").is_file()
        assert (run_dir / "meeting-summary.md").is_file()
