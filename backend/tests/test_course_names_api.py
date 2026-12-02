"""Course names are readable, unique, and based on recorded fields."""
import pytest
from dataclasses import asdict
from random import Random

from app.generation.config import GenerationConfig
from app.generation.vocabulary import OPTIONS

from .course_name_helpers import assert_course_names, client, create


@pytest.mark.parametrize("payload,count", [({}, 5), ({"courses": 17}, 17)])
def test_generated_course_names_follow_recorded_fields_after_reload(client, payload, count):
    detail, _ = create(client, payload)
    assert_course_names(detail, count)


@pytest.mark.parametrize("seed", [42, 7])
@pytest.mark.parametrize("mode", ["default", "single", "zero", "multiple"])
def test_300_courses_exhaust_catalog_and_skip_collisions(client, monkeypatch, seed, mode):
    payload = {"courses": 300, "seed": seed}
    if mode != "default":
        size = {"single": 1, "zero": 0, "multiple": 6}[mode]
        payload["attributes"] = asdict(GenerationConfig())["attributes"]
        payload["attributes"]["course_fields"] = {"minimum": size, "maximum": size}
    if mode == "single":
        original = Random.sample

        def single_field(rng, population, k, *, counts=None):
            if population == OPTIONS["course_fields"]:
                return ["人工智慧"]
            return original(rng, population, k, counts=counts)

        monkeypatch.setattr(Random, "sample", single_field)
    detail, _ = create(client, payload)
    courses = assert_course_names(detail, 300)
    if mode == "single":
        assert all(course["properties"]["領域"] == ["人工智慧"] for course in courses)
    if mode == "multiple":
        assert all(len(course["properties"]["領域"]) == 6 for course in courses)
    if mode in {"single", "zero"}:
        stem = "人工智慧" if mode == "single" else "綜合研習"
        # The third catalog title also occurs as the first composed candidate.
        assert courses[2]["label"] == f"{stem}：基礎概念研習"
        assert courses[3]["label"] == f"{stem}：基礎概念探究"
        assert any("：" in course["label"] for course in courses[3:])


def test_course_count_is_not_limited_by_catalog_or_300(client):
    attributes = asdict(GenerationConfig())["attributes"]
    attributes["course_fields"] = {"minimum": 0, "maximum": 0}
    detail, _ = create(client, {"courses": 1001, "attributes": attributes})
    courses = assert_course_names(detail, 1001)
    assert any("與" in course["label"] for course in courses)


def test_saved_metadata_identifies_naming_resources(client):
    detail, _ = create(client)
    assert detail["generator_version"] == "1.5.0"
    resource = detail["naming_resources"]["courses"]
    assert resource["catalog_version"] == "synthetic-course-names-v1"
    assert resource["rule_version"] == "composed-names-v1"
    # Resource fingerprint captured from the unchanged 1.2.0 course catalog.
    assert resource["sha256"] == "6ef85b725ed437595057517c0c67857673ac8d3d9c32a9d4e0aac46c5240db01"
    assert "communities" in detail["naming_resources"]
