"""本機檔案儲存層的行為測試。"""
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.storage import Storage


def test_storage_rejects_unsafe_paths(tmp_path):
    storage = Storage(tmp_path)
    for segment in ("", ".", "..", "a/b", "a\\b", "a\x00b"):
        with pytest.raises(ValueError):
            storage.collection(segment)
    collection = storage.collection("valid")
    for name in ("", ".", "..", "a/b", "a\\b", "a\x00b"):
        with pytest.raises(ValueError):
            collection.write_json(name, {})
    assert collection.path("good.json") == tmp_path / "valid" / "good.json"


def test_write_json_replaces_content_without_temp_files(tmp_path):
    collection = Storage(tmp_path).collection("data")
    collection.write_json("record.json", {"name": "測試", "value": 1}, indent=2)
    text = (tmp_path / "data" / "record.json").read_text(encoding="utf-8")
    assert "測試" in text
    collection.write_json("record.json", {"name": "更新", "value": 2})
    assert collection.read_json("record.json") == {"name": "更新", "value": 2}
    assert not any(path.name.endswith(".tmp") for path in (tmp_path / "data").iterdir())


def test_write_once_keeps_first_record_and_is_idempotent(tmp_path):
    collection = Storage(tmp_path).collection("once")
    assert collection.write_json_once("item.json", {"value": 1}) is True
    assert collection.write_json_once("item.json", {"value": 2}) is False
    assert collection.read_json("item.json") == {"value": 1}
    assert not any(path.name.endswith(".tmp") for path in (tmp_path / "once").iterdir())


def test_write_once_has_one_winner_under_concurrency(tmp_path):
    collection = Storage(tmp_path).collection("race")

    def write(index):
        return collection.write_json_once("winner.json", {"index": index})

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(write, range(16)))
    assert results.count(True) == 1
    assert collection.read_json("winner.json")["index"] in range(16)
    assert not any(path.name.endswith(".tmp") for path in (tmp_path / "race").iterdir())


def test_names_children_remove_and_missing_directory(tmp_path):
    storage = Storage(tmp_path)
    missing = storage.collection("missing")
    assert missing.names() == []
    assert missing.children() == []
    collection = storage.collection("items")
    collection.write_json("b.json", {"v": 2})
    collection.write_json("a.json", {"v": 1})
    collection.write_bytes("tool.txt", b"x")
    assert collection.names() == ["a", "b"]
    assert collection.names("*.txt") == ["tool"]
    assert collection.exists("a.json")
    collection.delete("a.json")
    assert not collection.exists("a.json")
    child = collection.child("sub")
    child.write_json("nested.json", {"ok": True})
    assert [item.names() for item in collection.children()] == [["nested"]]
    assert json.loads(collection.path("b.json").read_text(encoding="utf-8")) == {"v": 2}
    collection.remove()
    assert not collection.exists("b.json")
