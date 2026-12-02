"""Public API helpers for course naming acceptance tests."""
import pytest
from fastapi.testclient import TestClient
from rdflib import Graph

from app.http import routes
from app.main import app


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    with TestClient(app) as api:
        yield api


def create(client, payload=None):
    response = client.post("/api/datasets", json=payload or {})
    assert response.status_code == 201, response.text
    metadata = response.json()
    identifier = metadata["id"]
    response = client.get(f"/api/datasets/{identifier}")
    assert response.status_code == 200
    detail = response.json()
    assert all(detail[key] == value for key, value in metadata.items())
    version = client.get(f"/api/datasets/{identifier}/history").json()["current_version"]
    saved = client.get(f"/api/datasets/{identifier}/versions/{version}").json()
    return detail, Graph().parse(data=saved["turtle"], format="turtle")


def assert_course_names(detail, count):
    courses = [entity for entity in detail["entities"] if entity["type"] == "course"]
    assert len(courses) == count
    assert len({course["label"] for course in courses}) == count
    for course in courses:
        name = course["label"]
        assert len(name) >= 4 and not any(character.isdigit() for character in name)
        fields = course["properties"].get("領域", [])
        if fields:
            assert any(field in name for field in fields)
        else:
            assert name.startswith("綜合研習")
            assert all(field not in name for field in
                       ("人工智慧", "資料科學", "網路安全", "程式設計", "數學", "音樂"))
        assert len(course["properties"]["難度"]) == 1
    return courses
