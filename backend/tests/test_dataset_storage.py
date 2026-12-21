"""資料集儲存介面的行為測試。"""
import json

import pytest

from app.datasets.store import DatasetStore
from app.validation.history import snapshot


def test_dataset_store_read_metadata_and_rejects_bad_ids(tmp_path):
    (tmp_path / "legacy.json").write_text(json.dumps({"id": "legacy"}), encoding="utf-8")
    store = DatasetStore(tmp_path)
    assert store.read_metadata("legacy") == {"id": "legacy"}
    with pytest.raises(FileNotFoundError):
        store.read_metadata("../legacy")
    with pytest.raises(FileNotFoundError):
        store.read_metadata("missing")


def test_read_snapshot_preserves_missing_and_tampered_errors(tmp_path):
    (tmp_path / "study.json").write_text('{"id": "study"}', encoding="utf-8")
    (tmp_path / "study.ttl").write_text("@prefix ex: <https://example.org/> .", encoding="utf-8")
    store = DatasetStore(tmp_path)
    version, _, _ = snapshot(store, "study")
    snapshot_path = tmp_path / "versions" / "study" / f"{version}.ttl"
    snapshot_path.write_bytes(b"tampered")
    with pytest.raises(ValueError):
        store.read_snapshot("study", version)
    with pytest.raises(FileNotFoundError):
        store.read_snapshot("study", "0" * 64)
