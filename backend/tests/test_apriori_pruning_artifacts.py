"""Section 7 六人未剪枝基準的封存產物與重跑命令契約。"""
import hashlib
import json
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
import run_apriori_pruning as script
from experiment_common import short_tuple

REPO = Path(__file__).resolve().parents[2]
PEOPLE = [f"https://example.org/rca-six/{name}" for name in "ABCDEF"]
FORMAL_RECORD = (
    REPO / "data" / "experiments" / "rca-research-comparisons"
    / "candidate-scope-comparison" / "runs" / "20261218T061026Z-71b1f5d3"
    / "records" / "community-experiments" / "candidateScopeSix"
    / "4d99537e7bab4caab107a38fbeaaa2ba.json"
)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _resolve(token):
    path = Path(token)
    return path.resolve() if path.is_absolute() else (REPO / path).resolve()


def _signature(result):
    candidates = result["candidate_selection"]["candidates"]
    by_id = {row["concept_id"]: row for row in candidates}
    communities = result["clustering_result"]["communities"]
    return {
        "concepts": {
            (tuple(sorted(short_tuple(row["extent"]))), frozenset(row["intent"]))
            for row in result["enumeration"]["concepts"]
        },
        "candidates": {
            (tuple(sorted(short_tuple(row["people"]))), frozenset(row["intent"]),
             tuple(sorted(row["relation_attributes"])),
             tuple(sorted(row["initial_concepts"])),
             frozenset(tuple(pair) for pair in row["supporting_pairs"]))
            for row in candidates
        },
        "communities": {
            (tuple(sorted(short_tuple(group["people"]))),
             frozenset((
                 tuple(sorted(short_tuple(by_id[source["candidate_id"]]["people"]))),
                 tuple(sorted(source["initial_concepts"])),
                 tuple(sorted(source["relation_attributes"])),
                 frozenset(tuple(pair) for pair in source["supporting_pairs"]),
             ) for source in group["candidate_sources"]))
            for group in communities
        },
        "overlap": tuple(sorted(short_tuple(result["clustering_result"]["overlapping_members"]))),
    }


@pytest.fixture(scope="module")
def baseline(tmp_path_factory):
    root = tmp_path_factory.mktemp("apriori-pruning-artifacts")
    info = script.run(output_root=root, run_id="artifact-run")
    run_dir = Path(info["run_dir"])
    return run_dir, root, {
        "result": json.loads((run_dir / "result.json").read_text(encoding="utf-8")),
        "settings": json.loads((run_dir / "settings.json").read_text(encoding="utf-8")),
        "manifest": json.loads((run_dir / "manifest.json").read_text(encoding="utf-8")),
        "context": json.loads((run_dir / "context.json").read_text(encoding="utf-8")),
        "summary": (run_dir / "meeting-summary.md").read_text(encoding="utf-8"),
    }


def test_run_saves_archived_context_settings_manifest_and_summary(baseline):
    run_dir, _, files = baseline
    context, result = files["context"], files["result"]
    manifest, settings = files["manifest"], files["settings"]
    assert context["format_version"] == 1
    assert context["dataset_id"] == "candidateScopeSix"
    assert context["matrix"]["people"] == PEOPLE
    assert len(context["matrix"]["columns"]) == 25
    original = context["matrix"]["original_attributes"]
    assert len(original["columns"]) == 13
    assert context["matrix"]["columns"][:13] == original["columns"]
    assert len(context["matrix"]["values"]) == 6
    assert all(len(row) == 25 and set(row) <= {0, 1}
               for row in context["matrix"]["values"])
    assert "interest:人工智慧" in original["by_person"][PEOPLE[0]]
    assert original["by_person"][PEOPLE[3]] == []
    attributes = context["matrix"]["relation_attributes"]
    assert len(attributes) == 12
    assert [row["id"] for row in attributes] == context["matrix"]["columns"][13:]
    assert all(
        len(row["supporting_pairs"]) == sum(
            len(pairs) for pairs in row["supporting_pairs_by_person"].values())
        for row in attributes)

    distance = context["distance"]
    assert distance["people"] == PEOPLE
    assert len(distance["matrix"]) == 6
    assert distance["threshold"] == 0.5 and distance["minimum_size"] == 3
    assert distance["selected_types"] == ["R1", "R2", "R3", "R4"]
    assert distance["algorithm_version"] == "maximal-cliques-v1"
    assert distance["weights"] == {"R1": 1.0, "R2": 2.0, "R3": 3.0, "R4": 5.0}
    assert distance["candidate_clustering_version"]
    assert context["settings"]["support_threshold"] == 3
    assert context["settings"]["pruning"] == {"enabled": False, "position": "none"}
    assert context["settings"]["enumerator_version"] == "close-by-one-v1"
    assert context["source"]["source_stage"] is None
    assert context["source"]["input_source"] == "snapshot_analysis"
    baseline_ref = context["formal_e5_baseline"]
    assert baseline_ref["formal_e5_run_id"] == FORMAL_RECORD.stem
    assert baseline_ref["e4_run_id"] == "5195c9dfc4d0409f8b8688c0504f12cc"
    assert (REPO / baseline_ref["record"]["path"]).is_file()
    assert _sha(REPO / baseline_ref["record"]["path"]) == baseline_ref["record"]["sha256"]
    assert baseline_ref["source_turtle"]["sha256"] == context["data_version"]
    assert result["context"]["sha256"] == _sha(run_dir / "context.json")

    assert manifest["run_id"] == result["run_id"] == "artifact-run"
    command = shlex.split(manifest["command"])
    assert _resolve(command[0]) == Path(sys.executable).resolve()
    assert command[1] == "backend/experiments/run_apriori_pruning.py"
    assert "--context" in manifest["rerun_command"]
    assert manifest["context"]["sha256"] == _sha(run_dir / "context.json")
    assert manifest["acceptance_passed"] is True
    assert manifest["environment"]["python_version"]
    assert manifest["rerun_command"] == result["rerun_command"]
    assert settings["run_id"] == "artifact-run"
    assert settings["context_file"] == manifest["context"]
    assert settings["settings"] == context["settings"]
    assert settings["environment"] == manifest["environment"]
    assert settings["distance_settings"]["threshold"] == 0.5
    assert settings["distance_settings"]["algorithm_version"] == "maximal-cliques-v1"
    assert "rerun_comparison" not in result

    summary = files["summary"]
    assert "六人未剪枝基準" in summary
    assert "重跑封存脈絡" in summary
    assert "A／B／C" in summary and "D／E／F" in summary
    assert "C／D／E／F" in summary
    assert "重疊成員：C" in summary
    assert "正式 E5 基準：執行" in summary
    assert "close-by-one-v1" in summary


def test_saved_rerun_command_reads_archived_context_and_matches(baseline):
    run_dir, root, files = baseline
    tokens = shlex.split(files["manifest"]["rerun_command"])
    assert _resolve(tokens[0]) == Path(sys.executable).resolve()
    assert tokens[1] == "backend/experiments/run_apriori_pruning.py"
    context_path = _resolve(tokens[tokens.index("--context") + 1])
    assert context_path == (run_dir / "context.json").resolve()
    completed = subprocess.run(
        tokens, cwd=REPO, check=True, capture_output=True, text=True)
    new_manifest_path = Path(completed.stdout.strip())
    new_dir = new_manifest_path.parent
    assert new_dir.parent == root and new_dir != run_dir
    new_result = json.loads((new_dir / "result.json").read_text(encoding="utf-8"))
    new_manifest = json.loads(new_manifest_path.read_text(encoding="utf-8"))
    assert new_result["acceptance"]["passed"] is True
    assert new_result["rerun_comparison"]["passed"] is True
    assert _signature(new_result) == _signature(files["result"])
    assert _sha(new_dir / "context.json") == _sha(run_dir / "context.json")
    assert new_result["source_record"]["run_id"] == "artifact-run"
    assert new_result["source_record"]["context"]["sha256"] == _sha(
        run_dir / "context.json")
    assert new_manifest["command"] == files["manifest"]["rerun_command"]
    assert new_manifest["acceptance_passed"] is True
    assert new_manifest["environment"]["python_version"]


def test_rerun_from_copied_archived_context_alone_reproduces_results(baseline, tmp_path):
    run_dir, _, files = baseline
    isolated = tmp_path / "isolated"
    isolated.mkdir()
    shutil.copyfile(run_dir / "context.json", isolated / "context.json")
    info = script.rerun(isolated / "context.json", output_root=tmp_path / "out",
                        run_id="isolated-rerun")
    result = info["result"]
    assert result["acceptance"]["passed"] is True
    assert "rerun_comparison" not in result
    assert _signature(result) == _signature(files["result"])
    assert result["context"]["sha256"] == _sha(isolated / "context.json")


def test_rerun_rejects_modified_archived_context(baseline, tmp_path):
    run_dir, _, _ = baseline
    broken = json.loads((run_dir / "context.json").read_text(encoding="utf-8"))
    broken["matrix"]["values"][0][-1] = 2
    path = tmp_path / "broken-context.json"
    path.write_text(json.dumps(broken), encoding="utf-8")
    with pytest.raises(ValueError):
        script.rerun(path, output_root=tmp_path / "out", run_id="broken-run")
