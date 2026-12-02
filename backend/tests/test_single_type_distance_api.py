"""Acceptance checks for single-type frequency-weighted distance queries."""
import pytest
from fastapi.testclient import TestClient

from app.http import routes
from app.main import app

ALICE, BOB, SOLO = "https://example.org/Alice", "https://example.org/Bob", "urn:person:Solo"


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    return TestClient(app)


def analysis(absence=0):
    return {
        "dataset_id": "study", "data_version": "snapshot-1",
        "coverage": {"R1": "complete", "R2": "complete", "R3": "complete", "R4": "complete"},
        "absence_interpretation": {"R1": absence, "R2": 0, "R3": 0, "R4": 0},
        "issues": [],
        "binary_relations": {
            "people": [ALICE, BOB, SOLO],
            "pairs": {"R1": [[ALICE, BOB]], "R2": [], "R3": [[ALICE, BOB]], "R4": []},
            "symmetric": True,
        },
    }


def query(client, *, coverage="complete", events=None, export=None, **changes):
    payload = {
        "analysis_export": export or analysis(), "selected_type": "R1",
        "start_date": "2026-01-01", "end_date": "2026-01-31",
        "observation_coverage": coverage, "events": events or [], **changes,
    }
    response = client.post("/api/relationship-analysis/single-type-distance", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def pair(result, first=ALICE, second=BOB):
    return next(row for row in result["results"] if row["people"] == [first, second])


def test_period_is_shared_and_primary_context_counts_each_event_once(api):
    result = query(api, events=[
        {"people": [BOB, ALICE], "date": "2025-12-31", "primary_type": "R1"},
        {"people": [ALICE, BOB], "date": "2026-01-01", "primary_type": "R1"},
        {"people": [BOB, ALICE], "date": "2026-01-20", "primary_type": "R1"},
        {"people": [ALICE, BOB], "date": "2026-02-01", "primary_type": "R1"},
        {"people": [ALICE, BOB], "date": "2026-01-05", "primary_type": "R3"},
    ])
    assert result["observation_period"] == {"start_date": "2026-01-01", "end_date": "2026-01-31"}
    row = pair(result)
    assert row["types"][0]["frequency"] == 2
    assert row["types"][0]["distance"] == pytest.approx(1 / 3)


@pytest.mark.parametrize("count, expected", [(0, 1), (1, 0.5), (3, 0.25)])
def test_known_frequency_distance_includes_zero_interactions(api, count, expected):
    events = [{"people": [ALICE, BOB], "date": "2026-01-15", "primary_type": "R1"}
              for _ in range(count)]
    row = pair(query(api, events=events))
    assert row["status"] == "calculated"
    assert row["types"][0]["distance"] == pytest.approx(expected)
    assert row["distance"] == pytest.approx(expected)


def test_single_type_total_distance_divides_by_selected_weight(api):
    profile = api.post("/api/relationship-weights", json={
        "weights": {"R1": 2, "R2": 2, "R3": 3, "R4": 5},
    }).json()
    events = [{"people": [ALICE, BOB], "date": "2026-01-15", "primary_type": "R1"}
              for _ in range(3)]
    row = pair(query(api, events=events, weight_version=profile["id"]))
    assert row["types"][0]["distance"] == pytest.approx(0.25)
    assert row["types"][0]["weight"] == 2
    assert row["distance"] == pytest.approx(0.125)


def test_statuses_distinguish_self_unrelated_and_insufficient(api):
    complete = query(api)
    assert pair(complete, ALICE, ALICE)["distance"] == 0
    assert pair(complete, ALICE, SOLO)["status"] == "no_direct_relationship"
    assert pair(complete, ALICE, SOLO)["distance_display"] == "∞"

    unknown = analysis("unknown")
    unavailable = pair(query(api, export=unknown), ALICE, SOLO)
    assert unavailable["status"] == "insufficient_data"
    assert unavailable["missing"] == [{"type": "R1", "information": "pair_interpretation"}]

    partial = pair(query(api, coverage="partial"))
    assert partial["status"] == "insufficient_data"
    assert partial["types"][0]["frequency"] is None
    assert partial["missing"][0]["information"] == "complete_observation"


def test_legacy_export_matches_rca_absence_fallback(api):
    export = analysis()
    export.pop("absence_interpretation")
    result = query(api, export=export)
    assert pair(result, ALICE, SOLO)["status"] == "no_direct_relationship"
    assert pair(result)["status"] == "calculated"

    export.pop("coverage")
    unknown = pair(query(api, export=export), ALICE, SOLO)
    assert unknown["status"] == "insufficient_data"


@pytest.mark.parametrize("fields", [
    {"start_date": "bad"}, {"end_date": "2025-01-01"}, {"selected_type": "R5"},
])
def test_rejects_invalid_query_parameters(api, fields):
    payload = {"analysis_export": analysis(), "selected_type": "R1",
               "start_date": "2026-01-01", "end_date": "2026-01-31"}
    payload.update(fields)
    response = api.post("/api/relationship-analysis/single-type-distance", json=payload)
    assert response.status_code == 422
