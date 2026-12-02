"""API acceptance assertions and controlled attribute sampling for joint naming."""
from dataclasses import asdict
from random import Random

import pytest

from app.generation.config import GenerationConfig
from app.generation.vocabulary import OPTIONS


def assert_community_names(detail, count):
    communities = [entity for entity in detail["entities"] if entity["type"] == "community"]
    assert len(communities) == count
    assert len({community["label"] for community in communities}) == count
    for community in communities:
        name = community["label"]
        assert len(name) >= 4 and not any(character.isdigit() for character in name)
        themes = community["properties"].get("主題", [])
        if themes:
            assert any(theme in name for theme in themes)
        else:
            assert name.startswith("探索交流")
            assert all(theme not in name for theme in OPTIONS["community_themes"])
        assert len(community["properties"]["社團類型"]) == 1
        kind = community["properties"]["社團類型"][0]
        if kind == "研究團隊":
            assert name.endswith(("研究團隊", "研究小組", "研究協作團隊", "研究專題組"))
        else:
            assert kind == "興趣社團"
            assert "研究" not in name
            assert name.endswith(("研習社", "探索社", "欣賞社", "創作社", "交流社",
                                  "研習會", "實踐社群", "同好社"))
    return communities


@pytest.fixture
def joint_case(monkeypatch, request):
    mode = request.param
    payload = {"courses": 300, "communities": 100}
    if mode != "default":
        size = {"single": 1, "zero": 0, "multiple": 6}[mode]
        payload["attributes"] = asdict(GenerationConfig())["attributes"]
        for field in ("course_fields", "community_themes"):
            payload["attributes"][field] = {"minimum": size, "maximum": size}
    if mode == "single":
        original = Random.sample

        def shared_subject(rng, population, k, *, counts=None):
            if population in (OPTIONS["course_fields"], OPTIONS["community_themes"]):
                return ["人工智慧"]
            return original(rng, population, k, counts=counts)

        monkeypatch.setattr(Random, "sample", shared_subject)
    return payload
