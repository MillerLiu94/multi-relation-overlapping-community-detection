"""Frozen synthetic course catalog; changes require a resource version bump."""
from types import MappingProxyType

from rdflib import Graph, Literal, URIRef

from .naming import NamingRule, UniqueNames, resource_metadata
from ..vocabulary import EX, FIELD, FOAF

RESOURCE_VERSION = "synthetic-course-names-v1"
QUALIFIERS = ("基礎", "進階", "整合", "比較", "實務", "創新",
              "跨域", "互動", "情境", "開放", "協作", "專題")
FOCUSES = ("概念", "案例", "方法", "策略", "工具", "流程", "觀點", "架構")
FORMS = ("研習", "探究", "工作坊", "專論")


def _rule(stem: str, titles: tuple[str, ...]) -> NamingRule:
    return NamingRule(titles, stem, QUALIFIERS, FOCUSES, FORMS)


COURSE_RULES = MappingProxyType({
    EX["value/人工智慧"]: _rule("人工智慧", ("人工智慧導論", "人工智慧應用實務", "人工智慧：基礎概念研習")),
    EX["value/資料科學"]: _rule("資料科學", ("資料科學導論", "資料科學應用實務", "資料科學：基礎概念研習")),
    EX["value/網路安全"]: _rule("網路安全", ("網路安全導論", "網路安全防護實務", "網路安全：基礎概念研習")),
    EX["value/程式設計"]: _rule("程式設計", ("程式設計導論", "程式設計應用實務", "程式設計：基礎概念研習")),
    EX["value/數學"]: _rule("數學", ("數學思維導論", "數學建模實務", "數學：基礎概念研習")),
    EX["value/音樂"]: _rule("音樂", ("音樂欣賞導論", "音樂創作實務", "音樂：基礎概念研習")),
})
NEUTRAL_RULE = _rule("綜合研習", ("綜合研習課程", "綜合研習交流", "綜合研習：基礎概念研習"))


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
