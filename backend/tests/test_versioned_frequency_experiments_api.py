"""HTTP contracts for version-pinned E4/E5 frequency experiments."""
from itertools import combinations
import json
from pathlib import Path
from shutil import copyfile

import pytest
from fastapi.testclient import TestClient

from app.http import routes
from app.lattices.service import create as create_lattices
from app.main import app

DATASET = "/api/datasets/aecommunity"
EXPERIMENTS = DATASET + "/relationship-analysis/experiments"


@pytest.fixture
def study(monkeypatch, tmp_path):
    fixtures = Path(__file__).parent / "fixtures"
    for name in ("aecommunity.ttl", "aecommunity.json"):
        copyfile(fixtures / name, tmp_path / name)
    metadata = tmp_path / "aecommunity.json"
    content = json.loads(metadata.read_text(encoding="utf-8"))
    content.setdefault("generation_status", {})["blood"] = "unknown"
    metadata.write_text(json.dumps(content), encoding="utf-8")
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    client = TestClient(app)
    validation = client.post(DATASET + "/validations").json()
    create_lattices(routes.store, "aecommunity")
    analysis = client.get(DATASET + "/relationship-analysis",
                         params={"data_version": validation["version"]}).json()
    return client, tmp_path, validation["version"], analysis


def publish(client, data_version, events):
    return client.post(DATASET + "/interaction-data-versions", json={
        "data_version": data_version,
        "event_period": {"start_date": "2026-01-01", "end_date": "2026-01-31"},
        "events": events,
        "observation_coverage": {"batch_declarations": [{
            "start_date": "2026-01-01", "end_date": "2026-01-31"}]},
    })


def test_versioned_e4_e5_replay_and_pair_scoped_event_issues(study):
    client, directory, data_version, analysis = study
    people = sorted(analysis["binary_relations"]["people"])
    related_pair = tuple(analysis["binary_relations"]["pairs"]["R2"][0])
    known_absent = next(pair for pair in combinations(people, 2)
                        if list(pair) not in analysis["binary_relations"]["pairs"]["R1"])
    cross_group_pair = tuple(analysis["binary_relations"]["pairs"]["R3"][0])
    assert list(cross_group_pair) not in analysis["binary_relations"]["pairs"]["R2"]
    unknown_absent = next(pair for pair in combinations(people, 2)
                          if list(pair) not in analysis["binary_relations"]["pairs"]["R4"])
    conflict_events = [
        {"event_id": "known-in-range", "date": "2026-01-03",
         "people": list(known_absent), "primary_type": "R1"},
        {"event_id": "unknown-in-range", "date": "2026-01-04",
         "people": list(unknown_absent), "primary_type": "R4"},
        {"event_id": "outside-range", "date": "2026-01-25",
         "people": list(known_absent), "primary_type": "R1"},
    ]
    high_within_events = [
        {"event_id": f"r2-{day}", "date": f"2026-01-0{day}",
         "people": list(related_pair), "primary_type": "R2"}
        for day in (3, 4, 5, 6, 7)
    ]
    high_within_events += [{"event_id": "r3-cross-1", "date": "2026-01-08",
                            "people": list(cross_group_pair), "primary_type": "R3"}]
    high_within_events += conflict_events
    similar_frequency_events = [
        {"event_id": f"r2-balanced-{day}", "date": f"2026-01-0{day}",
         "people": list(related_pair), "primary_type": "R2"}
        for day in (3, 4, 5)
    ]
    similar_frequency_events += [
        {"event_id": f"r3-balanced-{day}", "date": f"2026-01-0{day}",
         "people": list(cross_group_pair), "primary_type": "R3"}
        for day in (6, 7, 8)
    ] + conflict_events
    first_version = publish(client, data_version, high_within_events).json()["id"]
    balanced_version = publish(client, data_version, similar_frequency_events).json()["id"]
    base = {"data_version": data_version, "mode": "E4", "thresholds": [0.5],
            "minimum_size": 3, "selected_types": ["R2", "R3"],
            "interaction_data_version": first_version,
            "start_date": "2026-01-01", "end_date": "2026-01-31"}
    original_response = client.post(EXPERIMENTS, json=base)
    assert original_response.status_code == 201, original_response.text
    original = original_response.json()
    assert original["config"]["interaction_data_version"] == first_version
    assert original["config"]["observation_period"] == {
        "start_date": "2026-01-01", "end_date": "2026-01-31"}
    assert original["input_basis"]["frequency_observation"]["observation_coverage"]
    pair_row = next(row for row in original["results"][0]["results"]
                    if row["people"] == list(related_pair))
    assert pair_row["types"][0]["frequency"] == 5
    balanced = client.post(EXPERIMENTS, json={**base,
        "interaction_data_version": balanced_version}).json()
    cross_row = next(row for row in original["results"][0]["results"]
                     if row["people"] == list(cross_group_pair))
    balanced_within = next(row for row in balanced["results"][0]["results"]
                           if row["people"] == list(related_pair))
    balanced_cross = next(row for row in balanced["results"][0]["results"]
                          if row["people"] == list(cross_group_pair))
    assert cross_row["types"][1]["frequency"] == 1
    assert balanced_within["types"][0]["frequency"] == 3
    assert balanced_cross["types"][1]["frequency"] == 3

    changed = client.post("/api/relationship-weights", json={
        "weights": {"R1": 1, "R2": 4, "R3": 3, "R4": 5}}).json()
    reweighted = client.post(EXPERIMENTS, json={**base, "weight_version": changed["id"]}).json()
    changed_pair = next(row for row in reweighted["results"][0]["results"]
                        if row["people"] == list(related_pair))
    assert changed_pair["types"][0]["frequency"] == pair_row["types"][0]["frequency"]
    assert changed_pair["distance"] != pair_row["distance"]

    e5_response = client.post(EXPERIMENTS, json={**base, "mode": "E5"})
    assert e5_response.status_code == 201, e5_response.text
    e5 = e5_response.json()
    paired_e4 = client.get(f"{EXPERIMENTS}/{e5['e4_run_id']}").json()
    assert paired_e4["config"]["interaction_data_version"] == first_version
    assert paired_e4["results"] == e5["e4_results"]

    corrected_events = high_within_events + [{"event_id": "r2-corrected", "date": "2026-01-09",
                                              "people": list(related_pair), "primary_type": "R2"}]
    corrected_version = publish(client, data_version, corrected_events).json()["id"]
    assert corrected_version != first_version
    replay_e4 = client.post(f"{EXPERIMENTS}/{original['id']}/replay").json()
    replay_e5_response = client.post(f"{EXPERIMENTS}/{e5['id']}/replay")
    assert replay_e5_response.status_code == 201, replay_e5_response.text
    replay_e5 = replay_e5_response.json()
    assert replay_e4["config"]["interaction_data_version"] == first_version
    assert replay_e4["results"] == original["results"]
    assert replay_e5["e4_results"] == e5["e4_results"]
    assert replay_e5["config"]["interaction_data_version"] == first_version

    rdf_path = directory / "aecommunity.ttl"
    rdf_path.write_text(rdf_path.read_text(encoding="utf-8") + "\n# newer RDF snapshot\n",
                        encoding="utf-8")
    new_data_version = client.post(DATASET + "/validations").json()["version"]
    new_event_version = publish(client, new_data_version, corrected_events).json()["id"]
    mismatch = client.post(EXPERIMENTS, json={**base,
        "interaction_data_version": new_event_version})
    assert mismatch.status_code == 422
    assert "快照不相符" in mismatch.json()["detail"]

    issue_run = client.post(EXPERIMENTS, json={**base, "selected_types": ["R1", "R4"],
        "start_date": "2026-01-01", "end_date": "2026-01-15"}).json()
    issues = issue_run["results"][0]["event_relationship_issues"]
    assert {item["event_ids"][0] for item in issues} == {"known-in-range", "unknown-in-range"}
    assert {item["relationship_interpretation"] for item in issues} == {0, "unknown"}
    assert all(item["events"][0]["event_id"] in item["event_ids"] for item in issues)
    assert issue_run["results"][0]["status"] == "insufficient_data"
    confirmed_only = client.post(EXPERIMENTS, json={**base, "selected_types": ["R1"],
        "start_date": "2026-01-01", "end_date": "2026-01-15"}).json()
    assert confirmed_only["results"][0]["status"] == "insufficient_data"
    assert confirmed_only["results"][0]["event_relationship_issues"][0][
        "relationship_interpretation"] == 0

    version_path = directory / "interaction-data-versions" / "aecommunity" / f"{first_version}.json"
    version_path.unlink()
    missing = client.post(f"{EXPERIMENTS}/{e5['id']}/replay")
    assert missing.status_code == 404
    assert "互動事件資料版本" in missing.json()["detail"]


def test_replay_preserves_legacy_result_schema(study):
    client, directory, data_version, _ = study
    version = publish(client, data_version, []).json()["id"]
    base = {"data_version": data_version, "mode": "E4", "thresholds": [0.5],
            "minimum_size": 3, "selected_types": ["R2"],
            "interaction_data_version": version,
            "start_date": "2026-01-01", "end_date": "2026-01-31"}
    run = client.post(EXPERIMENTS, json=base)
    assert run.status_code == 201, run.text
    record = run.json()
    path = directory / "community-experiments" / "aecommunity" / f"{record['id']}.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    for result in saved["results"]:
        result.pop("event_relationship_issues", None)
    path.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
    replay = client.post(f"{EXPERIMENTS}/{record['id']}/replay")
    assert replay.status_code == 201, replay.text
    assert replay.json()["results"] == saved["results"]
