"""候選範圍研究腳本的保存產物契約。"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import run_candidate_scope_comparison as script


@pytest.fixture(scope="module")
def saved_run(tmp_path_factory):
    root = tmp_path_factory.mktemp("candidate-scope-artifacts")
    info = script.run(output_root=root, run_id="artifact-run")
    return Path(info["run_dir"]), info


def test_run_saves_inputs_settings_result_summary_and_versioned_records(saved_run):
    run_dir, info = saved_run
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    settings = json.loads((run_dir / "settings.json").read_text(encoding="utf-8"))
    result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    assert manifest["run_id"] == result["run_id"] == "artifact-run"
    assert manifest["result"] == "result.json"
    assert manifest["settings"] == "settings.json"
    assert manifest["meeting_summary"] == "meeting-summary.md"
    assert settings["comparison"]["study_group"]
    assert result["acceptance"]["passed"] is True
    assert Path(info["result_path"]) == run_dir / "result.json"

    for key, case in result["cases"].items():
        ttl = run_dir / case["inputs"]["turtle"]["path"]
        metadata = run_dir / case["inputs"]["metadata"]["path"]
        assert ttl.is_file() and metadata.is_file()
        assert hashlib.sha256(ttl.read_bytes()).hexdigest() == case["inputs"]["turtle"]["sha256"]
        assert hashlib.sha256(metadata.read_bytes()).hexdigest() == case["inputs"]["metadata"]["sha256"]
        assert hashlib.sha256(ttl.read_bytes()).hexdigest() == case["data_version"]
        assert manifest["cases"][key]["original_run_id"] == case["records"]["original_run_id"]
        assert (run_dir / case["records"]["original_record"]).is_file()
        assert (run_dir / case["records"]["replay_record"]).is_file()
        assert (run_dir / "records" / "versions" / case["dataset_id"]
                / f"{case['data_version']}.ttl").is_file()
        assert (run_dir / "records" / "lattices" / case["dataset_id"]
                / f"{case['initial_lattice_id']}.json").is_file()
        actual = settings["cases"][key]
        assert actual["config"] == case["settings"]["config"]
        assert actual["config"]["mode"] == "E5"
        assert actual["config"]["thresholds"] == [0.5]
        assert actual["config"]["minimum_size"] == 3
        assert actual["candidate_rule"] == case["settings"]["candidate_rule"]
        assert actual["scaling_rule"] == "one_round_existential"
        assert actual["rca_rounds"] == 1
        assert actual["pair_version"] == case["settings"]["pair_version"]
        assert actual["data_version"] == case["data_version"]

    summary = (run_dir / "meeting-summary.md").read_text(encoding="utf-8")
    assert "候選範圍對照" in summary
    assert "五人" in summary and "六人" in summary
    assert "P／Q／R／S" in summary
    assert "C／D／E／F" in summary
    assert "relation_attributes_not_narrowed" in summary


def test_each_execution_writes_an_independent_run_directory(tmp_path):
    first = script.run(output_root=tmp_path)
    second = script.run(output_root=tmp_path)
    assert first["run_id"] != second["run_id"]
    first_dir, second_dir = Path(first["run_dir"]), Path(second["run_dir"])
    assert first_dir.is_dir() and second_dir.is_dir() and first_dir != second_dir
    first_result = json.loads((first_dir / "result.json").read_text(encoding="utf-8"))
    second_result = json.loads((second_dir / "result.json").read_text(encoding="utf-8"))
    assert first_result["run_id"] == first["run_id"]
    assert second_result["run_id"] == second["run_id"]
    assert (first_dir / "inputs" / "candidateScopeFive.ttl").is_file()
    assert (second_dir / "inputs" / "candidateScopeSix.ttl").is_file()
    assert json.loads((first_dir / "settings.json").read_text(encoding="utf-8"))[
        "run_id"] == first["run_id"]
    assert json.loads((second_dir / "settings.json").read_text(encoding="utf-8"))[
        "run_id"] == second["run_id"]
