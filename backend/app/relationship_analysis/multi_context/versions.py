"""內容雜湊與概念格版本識別。"""
import hashlib
import json


def content_hash(value):
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def content_version(prefix, value, length=16):
    return prefix + content_hash(value)[:length]


def canonical_concepts(concepts):
    return [{
        "id": concept["id"],
        "objects": sorted(concept["objects"]),
        "attributes": sorted(concept["attributes"]),
        "upper": sorted(concept["upper"]),
        "lower": sorted(concept["lower"]),
    } for concept in sorted(concepts, key=lambda item: str(item["id"]))]


def lattice_version(round_number, concepts):
    return content_version(f"lattice-v{round_number}-", canonical_concepts(concepts))
