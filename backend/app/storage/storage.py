"""依根目錄建立安全的集合存取物件。"""
from pathlib import Path

from .collection import Collection
from .paths import validate_segment


class Storage:
    def __init__(self, root: Path | str):
        self._root = Path(root)

    def collection(self, *segments: str) -> Collection:
        parts = [validate_segment(segment) for segment in segments]
        return Collection(self._root.joinpath(*parts))
