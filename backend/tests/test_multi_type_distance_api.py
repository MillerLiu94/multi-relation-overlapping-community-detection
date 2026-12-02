"""Acceptance checks for combined frequency-weighted distances."""
import pytest
from fastapi.testclient import TestClient

from app.http import routes
from app.main import app

ALICE, BOB, SOLO = "https://example.org/Alice", "https://example.org/Bob", "urn:person:Solo"


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    return TestClient(app)


def export(absence=None):
    absence = absence or {kind: 0 for kind in ("R1", "R2", "R3", "R4")}
    return {"dataset_id": "study", "data_version": "snapshot-1",
            "coverage": {kind: "complete" for kind in absence},
            "absence_interpretation": absence, "issues": [],
            "binary_relations": {"people": [ALICE, BOB, SOLO],
                "pairs": {"R1": [[ALICE, BOB]], "R2": [],
                          "R3": [[ALICE, BOB]], "R4": [[ALICE, BOB]]},
                "symmetric": True}}


def query(api, *, chosen=("R1", "R4"), data=None, coverage="complete", events=None, **extra):
    payload = {"analysis_export": data or export(), "selected_types": list(chosen),
        "start_date": "2026-01-01", "end_date": "2026-01-31",
        "observation_coverage": coverage, "events": events or [], **extra}
    response = api.post("/api/relationship-analysis/single-type-distance", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def get_pair(result, first=ALICE, second=BOB):
    return next(row for row in result["results"] if row["people"] == [first, second])


def test_combines_selected_established_types_with_shared_period_and_primary_context(api):
    events = ([{"people": [ALICE, BOB], "date": "2026-01-03", "primary_type": "R1"}]
              * 3 + [{"people": [BOB, ALICE], "date": "2026-01-10", "primary_type": "R3"}])
    result = query(api, events=events)
    row = get_pair(result)
    assert result["selected_types"] == ["R1", "R4"]
    assert row["distance"] == pytest.approx(1 / 9)
    assert [(item["type"], item["frequency"], item["distance"])
            for item in row["types"]] == [("R1", 3, 0.25), ("R4", 0, 1)]
    assert get_pair(result, ALICE, ALICE)["distance"] == 0
    assert get_pair(result, ALICE, SOLO)["distance_display"] == "∞"


def test_higher_established_type_weight_shortens_combined_distance(api):
    baseline = get_pair(query(api))["distance"]
    profile = api.post("/api/relationship-weights", json={
        "weights": {"R1": 1, "R2": 2, "R3": 3, "R4": 10}}).json()
    weighted = get_pair(query(api, weight_version=profile["id"]))
    assert weighted["distance"] < baseline
    assert [item["type"] for item in weighted["types"]] == ["R1", "R4"]


def test_unknown_interpretation_and_incomplete_frequency_keep_calculable_types(api):
    unknown = export({"R1": 0, "R2": "unknown", "R3": 0, "R4": 0})
    row = get_pair(query(api, chosen=("R1", "R2", "R4"), data=unknown))
    assert row["status"] == "insufficient_data"
    assert row["missing"] == [{"type": "R2", "information": "pair_interpretation"}]
    assert [item["type"] for item in row["types"]] == ["R1", "R4"]

    partial = get_pair(query(api, coverage="partial"))
    assert partial["status"] == "insufficient_data"
    assert partial["missing"] == [
        {"type": "R1", "information": "complete_observation"},
        {"type": "R4", "information": "complete_observation"}]
    assert [item["type"] for item in partial["types"]] == ["R1", "R4"]
    assert all(item["frequency"] is None for item in partial["types"])
