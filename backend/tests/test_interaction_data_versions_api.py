"""HTTP acceptance checks for immutable interaction-data versions."""
import pytest
from fastapi.testclient import TestClient
from rdflib import RDF
from copy import deepcopy

from app.generation.vocabulary import FOAF
from app.http import routes
from app.main import app


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    return TestClient(app)


def study(api):
    response = api.post("/api/datasets", json={
        "students": 2, "teachers": 0, "overlapping_people": 0,
        "courses": 1, "communities": 0, "seed": 42,
    })
    assert response.status_code == 201, response.text
    identifier = response.json()["id"]
    graph, _ = routes.store.load(identifier)
    people = sorted(map(str, graph.subjects(RDF.type, FOAF.Person)))
    data_version = api.get(f"/api/datasets/{identifier}/relationship-analysis").json()["data_version"]
    export = {
        "dataset_id": identifier, "data_version": data_version,
        "coverage": {kind: "complete" for kind in ("R1", "R2", "R3", "R4")},
        "absence_interpretation": {kind: 0 for kind in ("R1", "R2", "R3", "R4")},
        "issues": [], "binary_relations": {
            "people": people, "pairs": {"R1": [people], "R2": [], "R3": [], "R4": [people]},
            "symmetric": True,
        },
    }
    return identifier, data_version, people, export


def publish_payload(data_version, people):
    first, second = people
    return {
        "data_version": data_version,
        "event_period": {"start_date": "2026-01-01", "end_date": "2026-01-31"},
        "events": [
            {"event_id": "e1", "date": "2026-01-02", "people": [first, second], "primary_type": "R1"},
            {"event_id": "e1", "date": "2026-01-02", "people": [second, first], "primary_type": "R1"},
            {"event_id": "e2", "date": "2026-01-03", "people": [first, second], "primary_type": "R1"},
            {"event_id": "e3", "date": "2026-01-03", "people": [first, second], "primary_type": "R1"},
        ],
        "observation_coverage": {
            "batch_declarations": [
                {"start_date": "2026-01-01", "end_date": "2026-01-15"},
                {"start_date": "2026-01-16", "end_date": "2026-01-18"},
            ],
            "exceptions": [{"people": [second, first], "type": "R1",
                            "start_date": "2026-01-05", "end_date": "2026-01-06",
                            "state": "unknown"}],
        },
    }


def version_query(api, identifier, event_version, export, start, end, kinds=("R1",)):
    response = api.post(
        f"/api/datasets/{identifier}/relationship-analysis/versioned-distance",
        json={"interaction_data_version": event_version, "analysis_export": export,
              "selected_types": list(kinds), "start_date": start, "end_date": end},
    )
    return response


def test_publish_retrieve_and_query_multiple_subperiods(api):
    identifier, data_version, people, export = study(api)
    response = api.post(f"/api/datasets/{identifier}/interaction-data-versions",
                        json=publish_payload(data_version, people))
    assert response.status_code == 201, response.text
    version = response.json()["id"]
    assert len(response.json()["events"]) == 3
    assert response.json()["observation_coverage"]["batch_declarations"] == [
        {"start_date": "2026-01-01", "end_date": "2026-01-18"}]
    assert api.get(f"/api/datasets/{identifier}/interaction-data-versions/{version}").json() == response.json()
    assert [item["id"] for item in api.get(
        f"/api/datasets/{identifier}/interaction-data-versions").json()["versions"]] == [version]

    early = version_query(api, identifier, version, export, "2026-01-01", "2026-01-04",
                          ("R1", "R4")).json()
    row = next(row for row in early["results"] if row["people"] == people)
    assert early["interaction_data_version"] == version
    assert early["observation_period"] == {"start_date": "2026-01-01", "end_date": "2026-01-04"}
    assert [item["frequency"] for item in row["types"]] == [3, 0]
    assert row["distance"] == pytest.approx(1 / 9)

    empty = version_query(api, identifier, version, export, "2026-01-10", "2026-01-12",
                          ("R1", "R4")).json()
    empty_row = next(row for row in empty["results"] if row["people"] == people)
    assert [item["frequency"] for item in empty_row["types"]] == [0, 0]
    assert empty_row["distance"] == pytest.approx(1 / 6)
    unknown = version_query(api, identifier, version, export, "2026-01-05", "2026-01-08",
                            ("R1", "R4")).json()
    unknown_row = next(row for row in unknown["results"] if row["people"] == people)
    assert unknown_row["status"] == "insufficient_data"
    assert unknown_row["missing"][0]["information"] == "complete_observation"
    assert [(item["type"], item["frequency"], item["distance"])
            for item in unknown_row["types"]] == [("R1", None, None), ("R4", 0, 1)]
    uncovered = version_query(api, identifier, version, export, "2026-01-20", "2026-01-22",
                              ("R1", "R4")).json()
    uncovered_row = next(row for row in uncovered["results"] if row["people"] == people)
    assert uncovered_row["status"] == "insufficient_data"
    assert any(item["information"] == "complete_observation" for item in uncovered_row["missing"])
    no_relation = version_query(api, identifier, version, export, "2026-01-10", "2026-01-12",
                                ("R3",)).json()
    no_relation_row = next(row for row in no_relation["results"] if row["people"] == people)
    self_row = next(row for row in no_relation["results"] if row["people"] == [people[0], people[0]])
    assert no_relation_row["status"] == "no_direct_relationship"
    assert no_relation_row["distance_display"] == "∞" and self_row["distance"] == 0

    corrected = deepcopy(publish_payload(data_version, people))
    corrected["events"].append({"event_id": "e4", "date": "2026-01-07",
                                 "people": people, "primary_type": "R1"})
    revised = api.post(f"/api/datasets/{identifier}/interaction-data-versions", json=corrected).json()
    assert revised["id"] != version and len(revised["events"]) == 4
    assert len(api.get(f"/api/datasets/{identifier}/interaction-data-versions/{version}").json()["events"]) == 3


def test_publish_rejects_conflicting_event_ids_without_partial_version(api):
    identifier, data_version, people, _ = study(api)
    payload = publish_payload(data_version, people)
    payload["events"][1]["date"] = "2026-01-10"
    response = api.post(f"/api/datasets/{identifier}/interaction-data-versions", json=payload)
    assert response.status_code == 422
    assert "e1" in response.text and "date" in response.text
    assert api.get(f"/api/datasets/{identifier}/interaction-data-versions").json()["versions"] == []
    payload = publish_payload(data_version, people)
    payload["events"][0]["date"] = "2025-12-31"
    response = api.post(f"/api/datasets/{identifier}/interaction-data-versions", json=payload)
    assert response.status_code == 422 and "events[0].date" in response.text
    assert api.get(f"/api/datasets/{identifier}/interaction-data-versions").json()["versions"] == []


def test_versioned_query_rejects_snapshot_mismatch_and_out_of_period(api):
    identifier, data_version, people, export = study(api)
    version = api.post(f"/api/datasets/{identifier}/interaction-data-versions",
                       json=publish_payload(data_version, people)).json()["id"]
    mismatch = {**export, "data_version": "f" * 64}
    response = version_query(api, identifier, version, mismatch, "2026-01-01", "2026-01-02")
    assert response.status_code == 422 and "快照" in response.text
    response = version_query(api, identifier, version, export, "2025-12-31", "2026-01-02")
    assert response.status_code == 422 and "事件資料期間" in response.text


def test_specific_coverage_conflicts_and_unestablished_event_pairs_are_reported(api):
    identifier, data_version, people, export = study(api)
    payload = publish_payload(data_version, people)
    payload["observation_coverage"]["exceptions"].append({
        "people": people, "type": "R1", "start_date": "2026-01-06",
        "end_date": "2026-01-07", "state": "complete",
    })
    conflict = api.post(f"/api/datasets/{identifier}/interaction-data-versions", json=payload)
    assert conflict.status_code == 422 and "衝突" in conflict.text
    assert api.get(f"/api/datasets/{identifier}/interaction-data-versions").json()["versions"] == []

    payload = publish_payload(data_version, people)
    for event in payload["events"]:
        event["primary_type"] = "R3"
    published = api.post(f"/api/datasets/{identifier}/interaction-data-versions", json=payload).json()
    response = version_query(api, identifier, published["id"], export,
                             "2026-01-01", "2026-01-04", ("R3",))
    assert response.status_code == 200, response.text
    result = response.json()
    row = next(row for row in result["results"] if row["people"] == people)
    assert row["status"] == "no_direct_relationship"
    assert row["distance_display"] == "∞"
    assert row["missing"] == []
    assert result["event_relationship_issues"][0]["relationship_interpretation"] == 0


def test_unknown_event_pair_remains_insufficient(api):
    identifier, data_version, people, export = study(api)
    unknown_export = deepcopy(export)
    unknown_export["coverage"]["R3"] = "unknown"
    unknown_export["absence_interpretation"]["R3"] = "unknown"
    payload = publish_payload(data_version, people)
    for event in payload["events"]:
        event["primary_type"] = "R3"
    published = api.post(f"/api/datasets/{identifier}/interaction-data-versions",
                         json=payload).json()
    response = version_query(api, identifier, published["id"], unknown_export,
                             "2026-01-01", "2026-01-04", ("R3",))
    assert response.status_code == 200, response.text
    result = response.json()
    row = next(row for row in result["results"] if row["people"] == people)
    assert row["status"] == "insufficient_data"
    assert {"type": "R3", "information": "event_without_established_relationship"} in row["missing"]
    assert result["event_relationship_issues"][0]["relationship_interpretation"] == "unknown"
    mixed = version_query(api, identifier, published["id"], export,
                          "2026-01-01", "2026-01-04", ("R1", "R3")).json()
    mixed_row = next(row for row in mixed["results"] if row["people"] == people)
    assert mixed_row["status"] == "calculated"
    assert mixed_row["distance"] == pytest.approx(1.0)
