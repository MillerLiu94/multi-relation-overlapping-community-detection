"""Immutable weight versions identified by their normalized content."""
import hashlib
import json
import math
import re
import sqlite3
from contextlib import closing, contextmanager

from ..errors import NotFoundError
from ..relation_catalog import RELATION_TYPES

DEFAULT_WEIGHTS = {"R1": 1, "R2": 2, "R3": 3, "R4": 5}
VERSION_PATTERN = re.compile(r"weights-v1-[0-9a-f]{64}")


def _encoded(weights):
    return json.dumps(weights, sort_keys=True, separators=(",", ":")).encode()


def _profile(values):
    if set(values) != set(RELATION_TYPES):
        raise ValueError("權重設定必須包含 R1、R2、R3、R4 各一個權重。")
    weights = {}
    for kind in RELATION_TYPES:
        value = values[kind]
        try:
            number = float(value) if type(value) in (int, float) else 0
        except OverflowError:
            number = math.inf
        if not math.isfinite(number) or number <= 0:
            raise ValueError(f"{kind} 的權重必須為有限正數。")
        weights[kind] = number
    version = hashlib.sha256(_encoded(weights)).hexdigest()
    return {"id": f"weights-v1-{version}", "weights": weights, "example": weights == DEFAULT_WEIGHTS}


EXAMPLE = _profile(DEFAULT_WEIGHTS)


def _database_path(store):
    return store.collection("relationship-weights").path("profiles.sqlite3")


@contextmanager
def _database(path):
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS profiles (version TEXT PRIMARY KEY, payload BLOB NOT NULL)"
        )
        yield connection


def _read(version, payload):
    profile = _profile(json.loads(payload))
    if profile["id"] != version:
        raise ValueError("權重設定的內容與版本識別碼不一致。")
    return profile


def list_weights(store):
    path = _database_path(store)
    if not path.is_file():
        return [EXAMPLE]
    with _database(path) as connection:
        rows = connection.execute("SELECT version, payload FROM profiles ORDER BY version")
        return [EXAMPLE, *(_read(version, payload) for version, payload in rows)]


def load_weights(store, version):
    if version is None or version == EXAMPLE["id"]:
        return EXAMPLE
    path = _database_path(store)
    if not VERSION_PATTERN.fullmatch(version) or not path.is_file():
        raise NotFoundError("找不到指定的權重版本。")
    with _database(path) as connection:
        row = connection.execute(
            "SELECT payload FROM profiles WHERE version = ?", (version,)
        ).fetchone()
    if row is None:
        raise NotFoundError("找不到指定的權重版本。")
    return _read(version, row[0])


def save_weights(store, values):
    profile = _profile(values)
    if profile["example"]:
        return profile
    path = _database_path(store)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _database(path) as connection:
        connection.execute("INSERT OR IGNORE INTO profiles (version, payload) VALUES (?, ?)",
                           (profile["id"], _encoded(profile["weights"])))
    return profile
