"""Regenerate compact threshold and formal comparison reports from saved runs."""
import json

from _locations import ARTIFACT_ROOT, FORMAL_RUNS

# 正式成果根目錄：manifest 內儲存的相對路徑（formal-runs/...）以此為基準。
ROOT = ARTIFACT_ROOT
RUNS = FORMAL_RUNS


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _calibration():
    manifest = _load(RUNS / "calibration" / "manifest.json")
    rows = []
    for index, relative in enumerate(manifest["records"]):
        record = _load(ROOT / relative)
        mode = record["config"]["mode"]
        scenario = "none" if mode != "E4" else ("assortative" if index == 2 else "balanced")
        for result in record["results"]:
            rows.append({"mode": mode, "frequency_scenario": scenario,
                         "threshold": result["threshold"],
                         "retained_edge_count": result["retained_edge_count"],
                         "status": result["status"], "communities": result["communities"]})
    return {"input": manifest["dataset"], "weight_version": _load(ROOT / manifest["records"][1])["config"]["weight_version"],
            "minimum_size": manifest["minimum_size"], "thresholds_strict_to_loose": manifest["thresholds"],
            "rows": rows}


def _formal():
    manifest = _load(RUNS / "manifest.json")
    cases = []
    for case in manifest["cases"]:
        event_inputs = [(name, path, _load(ROOT / path)) for name, path in
                        zip(case["frequency_scenarios"], case["event_files"], strict=True)]
        records = []
        for relative in case["records"]:
            record = _load(ROOT / relative)
            config = record["config"]
            mode, run_id = config["mode"], record["id"]
            scenario, event_file = frequency_input(config, event_inputs)
            evaluation = RUNS / f"{case['name']}-{mode}-{run_id}-evaluation.json"
            if not evaluation.is_file():
                raise FileNotFoundError(evaluation)
            records.append({"mode": mode, "run_id": run_id, "status": record["results"][0]["status"],
                            "frequency_scenario": scenario,
                            "thresholds": [{"threshold": item.get("threshold", item.get("e4_threshold")),
                                            **({"experiment_type": item["experiment_type"]} if mode == "E1" else {}),
                                            "retained_edge_count": item.get("retained_edge_count",
                                                item.get("e4_retained_edge_count")),
                                            "communities": item["communities"]}
                                           for item in record["results"]],
                            "evaluation_file": evaluation.relative_to(ROOT).as_posix(),
                            "replay_audit": f"{case['name']}-{mode}-{run_id}-replay.json",
                            "event_files": [event_file] if event_file else [],
                            "rca_candidate_count": len(record.get("rca", {}).get("candidates", []))})
        cases.append({key: case[key] for key in (
            "name", "people", "expected_community_sizes", "overlap_count", "overlap_ratio_of_union", "seed")}
            | {"records": records, "event_files": case["event_files"]})
    return {"thresholds_strict_to_loose": manifest["thresholds"], "minimum_size": manifest["minimum_size"],
            "weight_version": next(_load(ROOT / c["records"][2])["config"]["weight_version"]
                                   for c in manifest["cases"]), "cases": cases}


def frequency_input(config, event_inputs):
    if config["mode"] not in {"E4", "E5"}:
        return "none", None
    matches = [(name, path) for name, path, data in event_inputs
               if data["events"] == config["events"]
               and data["coverage"] == config["observation_coverage"]
               and data["observation_period"] == config["observation_period"]]
    if len(matches) != 1:
        raise ValueError(f"{config['mode']} must match exactly one saved frequency scenario.")
    return matches[0]


def main():
    (RUNS / "calibration" / "threshold-report.json").write_text(
        json.dumps(_calibration(), ensure_ascii=False, indent=2), encoding="utf-8")
    (RUNS / "formal-report.json").write_text(json.dumps(_formal(), ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
