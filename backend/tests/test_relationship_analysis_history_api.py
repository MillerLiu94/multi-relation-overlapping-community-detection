"""Snapshot metadata and legacy export replay for relationship analysis."""
import json

import pytest
from fastapi.testclient import TestClient

from app.http import routes
from app.main import app


@pytest.fixture
def api(monkeypatch, tmp_path):
    store = routes.DatasetStore(tmp_path)
    monkeypatch.setattr(routes, "store", store)
    return TestClient(app), store


def test_historical_coverage_uses_snapshot_metadata_and_matching_export(api):
    client, store = api
    created = client.post("/api/datasets", json={
        "friends": {"minimum": 0, "maximum": 0},
        "blood": {"minimum": 0, "maximum": 0},
    }).json()
    url = f"/api/datasets/{created['id']}/relationship-analysis"
    first = client.get(url).json()
    metadata_path = store.directory / f"{created['id']}.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata["generation_status"]["friends"] = "not_generated"
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
    rdf_path = store.directory / f"{created['id']}.ttl"
    rdf_path.write_bytes(rdf_path.read_bytes() + b"\n# new current version\n")

    current = client.get(url).json()
    assert current["coverage"]["R3"] == "not_generated"
    historical = client.get(url, params={"data_version": first["data_version"]}).json()
    assert historical["coverage"] == first["coverage"]
    assert historical["absence_interpretation"] == first["absence_interpretation"]
    assert historical["generation"]["seed"] == first["generation"]["seed"]
    assert historical["snapshot_metadata_available"] is True
    assert historical["coverage_basis"]["scope"] == "snapshot"
    assert historical["coverage_basis"]["source"] == "snapshot_metadata"
    assert historical["generation"]["scope"] == "dataset"

    metadata_snapshot = (store.directory / "versions" / created["id"] /
                         f"{first['data_version']}.json")
    metadata_snapshot.unlink()
    unknown = client.get(url, params={"data_version": first["data_version"]}).json()
    assert unknown["coverage"]["R3"] == "unknown"
    assert unknown["absence_interpretation"]["R3"] == "unknown"
    assert unknown["snapshot_metadata_available"] is False
    assert unknown["coverage_basis"]["source"] == "unknown"
    recovered = client.post(f"{url}/replay", json={
        "data_version": first["data_version"], "coverage_export": first,
    })
    assert recovered.status_code == 200, recovered.text
    assert recovered.json()["coverage"] == first["coverage"]
    assert recovered.json()["absence_interpretation"] == first["absence_interpretation"]
    assert recovered.json()["issues"] == first["issues"]
    assert recovered.json()["coverage_basis"]["source"] == "matching_export"
    mismatch = client.post(f"{url}/replay", json={
        "data_version": current["data_version"], "coverage_export": first,
    })
    assert mismatch.status_code == 422
