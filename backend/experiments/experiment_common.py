"""研究實驗共用的名稱、JSON 寫入與小型容器工具。"""
import json
from pathlib import Path


def short(uri):
    return uri.rsplit("/", 1)[-1]


def short_tuple(uris):
    return tuple(sorted(short(uri) for uri in uris))


def display_names(uris, empty="（空集合）"):
    return "／".join(short(uri) for uri in uris) if uris else empty


def dict_or_empty(value):
    return value if isinstance(value, dict) else {}


def yes_no(value):
    return "是" if value else "否"


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")
