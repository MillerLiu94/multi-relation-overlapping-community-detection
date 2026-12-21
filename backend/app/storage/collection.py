"""集合目錄的原子檔案操作。"""
import json
import os
import shutil
from pathlib import Path
from uuid import uuid4

from .paths import validate_segment


class Collection:
    def __init__(self, directory: Path):
        self._directory = Path(directory)

    def path(self, name: str) -> Path:
        return self._directory / validate_segment(name)

    def exists(self, name: str) -> bool:
        return self.path(name).is_file()

    def read_bytes(self, name: str) -> bytes:
        return self.path(name).read_bytes()

    def read_json(self, name: str) -> dict:
        return json.loads(self.path(name).read_text(encoding="utf-8"))

    def names(self, pattern: str = "*.json") -> list[str]:
        if not self._directory.is_dir():
            return []
        return sorted(path.stem for path in self._directory.glob(pattern) if path.is_file())

    def _temporary(self, name: str) -> Path:
        self._directory.mkdir(parents=True, exist_ok=True)
        return self._directory / f".{validate_segment(name)}.{uuid4().hex}.tmp"

    def write_bytes(self, name: str, data: bytes) -> None:
        target = self.path(name)
        temporary = self._temporary(name)
        try:
            temporary.write_bytes(data)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)

    def write_json(self, name: str, record: dict, *, indent: int | None = None) -> None:
        self.write_bytes(name, _encode(record, indent))

    def write_bytes_once(self, name: str, data: bytes) -> bool:
        target = self.path(name)
        temporary = self._temporary(name)
        try:
            temporary.write_bytes(data)
            try:
                os.link(temporary, target)
            except FileExistsError:
                return False
        finally:
            temporary.unlink(missing_ok=True)
        return True

    def write_json_once(self, name: str, record: dict, *, indent: int | None = None) -> bool:
        return self.write_bytes_once(name, _encode(record, indent))

    def delete(self, name: str) -> None:
        self.path(name).unlink(missing_ok=True)

    def remove(self) -> None:
        shutil.rmtree(self._directory, ignore_errors=True)

    def child(self, name: str) -> "Collection":
        return Collection(self._directory / validate_segment(name))

    def children(self) -> list["Collection"]:
        if not self._directory.is_dir():
            return []
        paths = sorted(self._directory.iterdir(), key=lambda item: item.name)
        return [Collection(path) for path in paths if path.is_dir()]


def _encode(record: dict, indent: int | None) -> bytes:
    return json.dumps(record, ensure_ascii=False, indent=indent).encode("utf-8")
