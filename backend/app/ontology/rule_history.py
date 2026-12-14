"""Versioned, executable projections for person relationship history."""
from pathlib import Path

from rdflib import Graph

from ..generation.vocabulary import BIOLOGICAL_SIBLING_OF
from .kinship import SIBLING_LABEL
from .shared_participation import RULE_VERSION as CURRENT_RULE_VERSION
from .relationship_rules_v1 import (COURSE_RULE_VERSION, RULE_VERSION as PARTICIPATION_RULE_VERSION,
                                    person_relationships as participation_v1,
                                    shared_courses_v1)

# Each version points to frozen code and schema; a new version needs a new explicit entry.
_RULES = {
    COURSE_RULE_VERSION: {
        "label": "共同修課 v1（歷史）",
        "description": "依選課事實推導共同修課及課程證據。",
        "schema_file": "schema-shared-course-v1.ttl",
        "engine": "python-rdflib-shared-courses-v1",
        "project": shared_courses_v1,
        "analysis_types": ("R1",),
    },
    PARTICIPATION_RULE_VERSION: {
        "label": "完整人物關係 v1（最新）",
        "description": "依原始資料推導共同修課、共同社團、好友及血緣關係。",
        "schema_file": "schema-shared-participation-v1.ttl",
        "engine": "python-rdflib-shared-participation-v1",
        "project": participation_v1,
        "analysis_types": ("R1", "R2", "R3", "R4"),
    },
}
LATEST_RULE_VERSION = CURRENT_RULE_VERSION
if LATEST_RULE_VERSION not in _RULES:
    raise RuntimeError(f"Register frozen assets for latest rule version {LATEST_RULE_VERSION}.")


def available_rule_versions() -> list[dict]:
    versions = []
    for version, rule in _RULES.items():
        versions.append({"id": version, "label": rule["label"],
                         "description": rule["description"],
                         "latest": version == LATEST_RULE_VERSION,
                         "schema_url": f"/api/person-relationship-rules/{version}/schema",
                         "engine": rule["engine"]})
    return versions


def project(graph: Graph, metadata: dict, rule_version: str | None = None) -> dict:
    version = rule_version or LATEST_RULE_VERSION
    if version not in _RULES:
        raise ValueError(f"不支援推導規則版本：{version}")
    result = _RULES[version]["project"](graph, metadata)
    for relationship in result["relationships"]:
        relation_type = relationship["type"]
        if relation_type["id"] == str(BIOLOGICAL_SIBLING_OF):
            relation_type["label"] = SIBLING_LABEL
    result["rule_version"] = version
    if version == COURSE_RULE_VERSION:
        result["generation_status"] = {}
    return result


def schema_for(rule_version: str) -> str:
    if rule_version not in _RULES:
        raise ValueError(f"不支援推導規則版本：{rule_version}")
    path = Path(__file__).with_name(_RULES[rule_version]["schema_file"])
    return path.read_text(encoding="utf-8-sig")


def analysis_types_for(rule_version: str) -> tuple[str, ...]:
    if rule_version not in _RULES:
        raise ValueError(f"不支援人物關係分析規則版本：{rule_version}")
    return _RULES[rule_version]["analysis_types"]
