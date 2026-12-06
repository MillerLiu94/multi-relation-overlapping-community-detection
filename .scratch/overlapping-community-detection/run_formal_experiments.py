"""Create reproducible calibration and formal E1–E5 experiment records."""
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.datasets.store import DatasetStore
from app.http import routes
from app.lattices.service import create as create_lattices
from app.main import app
from formal_data import build_balanced_events, build_dataset, build_events

FIXTURE = ROOT / "backend" / "tests" / "fixtures"
ISSUES = ROOT / ".scratch" / "overlapping-community-detection"
THRESHOLDS = [0.2, 0.4, 0.5, 1.0]
CALIBRATION_THRESHOLDS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0]
PERIOD = ("2026-01-01", "2026-01-31")


def _request(client, path, payload, expected=201):
    response = client.post(path, json=payload)
    if response.status_code != expected:
        raise RuntimeError(f"{path}: {response.status_code} {response.text}")
    return response.json()


def _save_record(record):
    path = Path("formal-runs/store/community-experiments") / record["dataset_id"] / f"{record['id']}.json"
    return path.as_posix()


def _replay_audit(client, base, record, destination, case):
    destination.mkdir(parents=True, exist_ok=True)
    url = f"{base}/relationship-analysis/experiments/{record['id']}/replay"
    replay = _request(client, url, {})
    checks = {"config": replay["config"] == record["config"],
              "results": replay["results"] == record["results"]}
    if record["config"]["mode"] == "E5":
        checks["rca_candidates"] = replay["rca"]["candidates"] == record["rca"]["candidates"]
        checks["initial_lattice"] = all(replay["rca"][key] == record["rca"][key]
                                        for key in ("initial_lattice_id", "initial_concepts"))
        checks["e4_results"] = replay["e4_results"] == record["e4_results"]
    if not all(checks.values()):
        raise AssertionError(f"replay mismatch for {record['id']}: {checks}")
    audit = {"run_id": record["id"], "replay_id": replay["id"], "mode": record["config"]["mode"],
             "checks": checks, "passed": all(checks.values())}
    (destination / f"{case}-{record['config']['mode']}-{record['id']}-replay.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    replay_directory = routes.store.directory / "community-experiments" / record["dataset_id"]
    (replay_directory / f"{replay['id']}.json").unlink()
    if record["config"]["mode"] == "E5":
        (replay_directory / f"{replay['e4_run_id']}.json").unlink()
    return audit


def _write_event_input(destination, case, scenario, events):
    label = "balanced-r3" if scenario == "balanced" else scenario
    path = destination / "inputs" / f"{case}-{label}-events.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"observation_period": {"start_date": PERIOD[0], "end_date": PERIOD[1]},
                                "coverage": "complete", "events": events},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    return path.relative_to(ISSUES).as_posix()


def _run_and_evaluate(client, base, payload, expected, destination, case):
    record = _request(client, base + "/relationship-analysis/experiments", payload)
    _replay_audit(client, base, record, destination, case)
    evaluation = _request(client, f"{base}/relationship-analysis/experiments/{record['id']}/evaluation",
                          {"expected_communities": expected}, 200)
    (destination / f"{case}-{payload['mode']}-{record['id']}-evaluation.json").write_text(
        json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8")
    return _save_record(record)


def _run_case(client, identifier, expected, destination, case, scenarios=None):
    base = f"/api/datasets/{identifier}"
    validation = _request(client, base + "/validations", {})
    version = validation["version"]
    result_paths = []
    if scenarios is None:
        configs = [("E2", CALIBRATION_THRESHOLDS, []),
                   ("E3", CALIBRATION_THRESHOLDS, []),
                   ("E4", CALIBRATION_THRESHOLDS, build_events(expected, (), False)),
                   ("E4", CALIBRATION_THRESHOLDS, build_events(expected, (), True))]
        for mode, thresholds, events in configs:
            payload = {"mode": mode, "data_version": version, "thresholds": thresholds,
                       "minimum_size": 3}
            if mode == "E4":
                payload.update(events=events, start_date=PERIOD[0], end_date=PERIOD[1],
                               observation_coverage="complete")
            record = _request(client, base + "/relationship-analysis/experiments", payload)
            result_paths.append(_save_record(record))
            _replay_audit(client, base, record, destination, case)
        return result_paths
    create_lattices(routes.store, identifier)
    profiles = [("E1", [1.0], []), ("E2", THRESHOLDS, []), ("E3", THRESHOLDS, [])]
    profiles.extend((mode, THRESHOLDS, events)
                    for mode in ("E4", "E5") for events in scenarios.values())
    event_files = [_write_event_input(destination, case, label, events)
                   for label, events in scenarios.items()]
    for mode, thresholds, events in profiles:
        payload = {"mode": mode, "data_version": version, "thresholds": thresholds,
                   "minimum_size": 3}
        if mode in {"E4", "E5"}:
            payload.update(events=events, start_date=PERIOD[0], end_date=PERIOD[1],
                           observation_coverage="complete")
        result_paths.append(_run_and_evaluate(client, base, payload, expected, destination, case))
    return {"records": result_paths, "event_files": event_files}


def _write_threshold_decision(record_paths, destination):
    rows = []
    for index, relative in enumerate(record_paths):
        record = json.loads((ISSUES / relative).read_text(encoding="utf-8"))
        scenario = "none" if index < 2 else ("assortative" if index == 2 else "balanced")
        for result in record["results"]:
            rows.append(f"| {record['config']['mode']} | {scenario} | {result['threshold']:.1f} | "
                        f"{result['retained_edge_count']} | {result['communities']} |")
    report = ["# 正式門檻定案", "", "定案日：2026-11-29。正式執行開始前完成。", "",
              "## 預備試跑", "", "輸入為 `backend/tests/fixtures/aecommunity.ttl`，示範權重 R1=1、R2=2、R3=3、R4=5，最小群規模 3。E4 兩組使用同一 RDF、人物與觀察期間（2026-01-01 至 2026-01-31）；只更換事件頻率情境。完整設定、事件與 API 結果見 `manifest.json` 指向的紀錄。", "",
              "| 模式 | 頻率情境 | 門檻 | 保留連線數 | 人物社群 |", "|---|---|---:|---:|---|"]
    report.extend(rows)
    report.extend(["", "## 定案", "", "E2–E4 共用由嚴到鬆門檻 `[0.2, 0.4, 0.5, 1.0]`，每次最少三人；正式連線數報表固定列模式、頻率情境、門檻、保留連線數與人物社群。門檻同時涵蓋嚴格稀疏區、中段變化、五人案例基準附近與寬鬆端，並在預備結果中跨過不同連線數。", "", "正式預期社群只用於完成分群後的 ONMI 與重疊成員評分，門檻選擇及候選產生不讀取預期社群。正式合成資料配置為 12、18、24 人，兩個預期群各為 6、10、15 人；交集分別 0、2、6 人（交集占聯集 0%、11.1%、25%）。", "", "依已驗收的一輪 RCA 流程，正式 E5 固定執行一輪，完成第一次縮放及候選提出後停止，不做剪枝；最小群規模為三人。"])
    destination.write_text("\n".join(report) + "\n", encoding="utf-8")


def main():
    artifact_root = ISSUES / "formal-runs"
    temp_root = artifact_root / "store"
    original_store = routes.store
    store = DatasetStore(temp_root)
    routes.store = store
    try:
        with TestClient(app) as client:
            cases = [("small", 6, 6, 0, 812), ("medium", 10, 10, 2, 916),
                     ("large", 15, 15, 6, 1024)]
            fixture_id = "aecommunity"
            calibration_ttl = "aecommunity.ttl"
            (store.directory / calibration_ttl).write_text(
                (FIXTURE / calibration_ttl).read_text(encoding="utf-8"), encoding="utf-8", newline="\r\n")
            shutil.copyfile(FIXTURE / "aecommunity.json", store.directory / "aecommunity.json")
            prep = _run_case(client, fixture_id, [["https://example.org/ae-community/" + p
                                                   for p in "ABC"],
                                                  ["https://example.org/ae-community/" + p
                                                   for p in "CDE"]],
                             artifact_root / "calibration", "aecommunity")
            calibration_manifest = {"dataset": "backend/tests/fixtures/aecommunity.ttl",
                "thresholds": CALIBRATION_THRESHOLDS, "formal_thresholds": THRESHOLDS,
                "minimum_size": 3, "records": prep,
                "report_columns": ["mode", "frequency_scenario", "threshold", "retained_edge_count", "communities"]}
            (artifact_root / "calibration" / "manifest.json").write_text(
                json.dumps(calibration_manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            _write_threshold_decision(prep, artifact_root / "calibration" / "threshold-decision.md")
            manifest = {"thresholds": THRESHOLDS, "minimum_size": 3, "cases": []}
            for name, first_size, second_size, overlap, seed in cases:
                identifier = f"formal{seed}"
                expected, bridges = build_dataset(
                    store, identifier, [first_size, second_size], overlap, seed)
                turtle = store.directory / f"{identifier}.ttl"
                scenarios = {"assortative": build_events(expected, bridges, False),
                             "balanced": build_balanced_events(turtle)}
                (artifact_root / "inputs").mkdir(parents=True, exist_ok=True)
                shutil.copyfile(turtle, artifact_root / "inputs" / f"{name}.ttl")
                shutil.copyfile(store.directory / f"{identifier}.json", artifact_root / "inputs" / f"{name}.json")
                paths = _run_case(client, identifier, expected, artifact_root, name, scenarios)
                manifest["cases"].append({"name": name, "people": first_size + second_size - overlap,
                    "expected_community_sizes": [first_size, second_size], "overlap_count": overlap,
                    "overlap_ratio_of_union": overlap / (first_size + second_size - overlap),
                    "seed": seed, "expected_communities": expected,
                    "frequency_scenarios": list(scenarios), **paths})
            (artifact_root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        routes.store = original_store


if __name__ == "__main__":
    main()
