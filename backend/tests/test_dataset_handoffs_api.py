import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.datasets.store import DatasetStore
from app.http import routes
from app.main import app
from app.validation.history import snapshot


def test_handoffs_pin_snapshot_and_schema_versions(monkeypatch, tmp_path):
    source = Path(__file__).parent / "fixtures" / "reference.ttl"
    original = source.read_bytes()
    (tmp_path / "legacy.ttl").write_bytes(original)
    (tmp_path / "legacy.json").write_text('{"id":"legacy"}', encoding="utf-8")
    store = DatasetStore(tmp_path)
    monkeypatch.setattr(routes, "store", store)
    version, _, _ = snapshot(store, "legacy")
    client = TestClient(app)

    schemas = [
        "shared-course-v1",
        "shared-participation-v1",
    ]
    schema_versions = []
    for rule_version in schemas:
        schema = client.get(
            f"/api/person-relationship-rules/{rule_version}/schema").json()["turtle"]
        schema_versions.append(hashlib.sha256(schema.encode("utf-8")).hexdigest())

    (tmp_path / "legacy.ttl").write_bytes(original + b"\n# current snapshot changed")
    handoffs = []
    for schema_version in schema_versions:
        response = client.post("/api/datasets/legacy/handoffs", json={
            "data_version": version, "schema_version": schema_version,
        })
        assert response.status_code == 201
        handoffs.append(response.json())

    assert {item["dataset_id"] for item in handoffs} == {"legacy"}
    assert {item["data_version"] for item in handoffs} == {version}
    assert {item["schema_version"] for item in handoffs} == set(schema_versions)
    records = client.get("/api/datasets/legacy/handoffs").json()
    assert {item["id"] for item in records} == {item["id"] for item in handoffs}
    for handoff in handoffs:
        result_input = client.get(
            f"/api/datasets/legacy/handoffs/{handoff['id']}").json()
        assert result_input["dataset_id"] == "legacy"
        assert result_input["data_version"] == version
        assert result_input["schema_version"] == handoff["schema_version"]
        assert result_input["turtle"].encode("utf-8") == original

    assert client.get(f"/api/datasets/legacy/versions/{version}").json()["turtle"].encode(
        "utf-8") == original
    detail = client.get("/api/datasets/legacy").json()
    assert detail["provenance"] == {
        "generator_version": "unknown", "config": "unknown", "seed": "unknown",
        "naming_resources": "unknown", "created_at": "unknown",
        "person_relationship_rule_version": "unknown", "generation_status": "unknown",
    }


def test_handoff_rejects_missing_snapshot_without_using_current(monkeypatch, tmp_path):
    (tmp_path / "legacy.ttl").write_text("@prefix ex: <https://example.test/> .", encoding="utf-8")
    (tmp_path / "legacy.json").write_text('{"id":"legacy"}', encoding="utf-8")
    monkeypatch.setattr(routes, "store", DatasetStore(tmp_path))
    response = TestClient(app).post("/api/datasets/legacy/handoffs", json={
        "data_version": "0" * 64, "schema_version": "schema-v1",
    })
    assert response.status_code == 404
    assert "未使用目前版本" in response.json()["detail"]
