"""App 工廠與依賴注入的行為測試。"""
from fastapi.testclient import TestClient

from app import main as main_module
from app.datasets.store import DatasetStore
from app.main import create_app


PAYLOAD = {"students": 2, "teachers": 0, "overlapping_people": 0,
           "courses": 1, "communities": 0, "seed": 42}


def test_create_app_isolates_injected_stores(tmp_path):
    first = TestClient(create_app(DatasetStore(tmp_path / "first")))
    second = TestClient(create_app(DatasetStore(tmp_path / "second")))
    first_id = first.post("/api/datasets", json=PAYLOAD).json()["id"]
    second_id = second.post("/api/datasets", json=PAYLOAD).json()["id"]
    assert [item["id"] for item in first.get("/api/datasets").json()] == [first_id]
    assert [item["id"] for item in second.get("/api/datasets").json()] == [second_id]


def test_create_app_lifespan_recovers_jobs(monkeypatch, tmp_path):
    store = DatasetStore(tmp_path)
    calls = []
    monkeypatch.setattr(main_module, "recover_interrupted", calls.append)
    with TestClient(create_app(store)):
        pass
    assert calls == [store]
