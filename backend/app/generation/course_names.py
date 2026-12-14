"""Frozen synthetic course catalog; changes require a resource version bump."""
from types import MappingProxyType

from rdflib import Graph, Literal, URIRef

from .naming import NamingRule, UniqueNames, resource_metadata
from .vocabulary import EX, FIELD, FOAF

RESOURCE_VERSION = "synthetic-course-names-v2"
TOPICS = ("基礎概念", "進階應用", "實務應用", "案例分析", "工具應用", "方法探討",
          "跨域應用", "專題研究", "技術入門", "原理解析", "問題解決", "實作演練",
          "專案實作", "實驗設計", "成果發表", "趨勢探討", "應用設計", "系統整合",
          "創新應用", "議題研討", "文獻導讀", "經驗分享", "個案研究", "專題討論")
FORMS = ("課程", "研習", "工作坊", "講座")


def _rule(stem: str, titles: tuple[str, ...]) -> NamingRule:
    return NamingRule(titles, stem, TOPICS, FORMS)


COURSE_RULES = MappingProxyType({
    EX["value/人工智慧"]: _rule("人工智慧", ("人工智慧導論", "人工智慧應用實務", "人工智慧基礎概念課程")),
    EX["value/資料科學"]: _rule("資料科學", ("資料科學導論", "資料科學應用實務", "資料科學基礎概念課程")),
    EX["value/網路安全"]: _rule("網路安全", ("網路安全導論", "網路安全防護實務", "網路安全基礎概念課程")),
    EX["value/程式設計"]: _rule("程式設計", ("程式設計導論", "程式設計應用實務", "程式設計基礎概念課程")),
    EX["value/數學"]: _rule("數學", ("數學思維導論", "數學建模實務", "數學基礎概念課程")),
    EX["value/音樂"]: _rule("音樂", ("音樂欣賞導論", "音樂創作實務", "音樂基礎概念課程")),
})
NEUTRAL_RULE = _rule("綜合研習", ("綜合研習課程", "綜合研習交流", "綜合研習基礎概念課程"))


def rules_for_fields(fields) -> tuple[NamingRule, ...]:
    values = sorted(set(fields), key=str)
    return tuple(COURSE_RULES[value] for value in values) if values else (NEUTRAL_RULE,)


def assign_course_names(graph: Graph, courses: list[URIRef]) -> None:
    names = UniqueNames()
    for course in courses:
        rules = rules_for_fields(graph.objects(course, FIELD))
        graph.set((course, FOAF.name, Literal(names.allocate(rules))))


def naming_resources() -> dict:
    return {"courses": resource_metadata(RESOURCE_VERSION, COURSE_RULES, NEUTRAL_RULE)}
