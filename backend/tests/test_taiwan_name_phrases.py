"""Readable phrase composition, collisions, and matching new-name validation."""
import pytest

from app.generation.course_names import COURSE_RULES
from app.generation.community_names import COMMUNITY_RULES
from app.generation.naming import UniqueNames
from app.generation.vocabulary import EX


@pytest.mark.parametrize("rule", [
    COURSE_RULES[EX["value/人工智慧"]],
    COMMUNITY_RULES[EX["興趣社團"]][EX["value/人工智慧"]],
    COMMUNITY_RULES[EX["研究團隊"]][EX["value/人工智慧"]],
])
def test_1001_names_keep_complete_phrases_without_adjacent_repetition(rule):
    allocator = UniqueNames()
    names = [allocator.allocate((rule,)) for _ in range(1001)]
    assert len(set(names)) == 1001
    assert all(rule.accepts(name) for name in names)
    assert any("與" in name for name in names)
    assert all("：" not in name and "協作" not in name for name in names)
    for topic in rule.topics:
        assert all(f"{topic}與{topic}" not in name for name in names)
    repeated = UniqueNames()
    assert names == [repeated.allocate((rule,)) for _ in range(1001)]


@pytest.mark.parametrize("name", [
    "人工智慧基礎與基礎概念研習",
    "人工智慧基礎概念與基礎概念研習",
    "人工智慧協作知識研習會",
    "人工智慧：基礎概念研習",
])
def test_new_course_rules_reject_word_fragments_and_adjacent_repetition(name):
    assert not COURSE_RULES[EX["value/人工智慧"]].accepts(name)


def test_full_topics_are_joined_before_the_course_ending():
    rule = COURSE_RULES[EX["value/人工智慧"]]
    assert rule.accepts("人工智慧基礎概念與進階應用工作坊")
