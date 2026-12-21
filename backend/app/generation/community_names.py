"""Frozen synthetic community catalog; changes require a resource version bump."""
from types import MappingProxyType

from rdflib import Graph, Literal, URIRef
from rdflib.term import Node

from .naming import NamingRule, UniqueNames, resource_metadata
from ..vocabulary import COMMUNITY_TYPE, EX, FOAF, THEME

RESOURCE_VERSION = "synthetic-community-names-v2"
QUALIFIERS = ("協作", "開放", "跨域", "互動", "多元", "自主",
              "共同", "創新", "持續", "在地", "新銳", "整合")
FOCUSES = ("知識", "創意", "經驗", "構想", "觀點", "成果", "心得", "計畫")
FORMS = ("交流社", "研習會", "探索社", "實踐社群")
RESEARCH_FOCUSES = ("方法", "理論", "模型", "策略", "觀點", "成果", "工具", "架構")
RESEARCH_FORMS = ("研究團隊", "研究小組", "研究協作團隊", "研究專題組")


def _rule(stem: str, titles: tuple[str, ...]) -> NamingRule:
    return NamingRule(titles, stem, QUALIFIERS, FOCUSES, FORMS)


INTEREST_RULES = MappingProxyType({
    EX["value/人工智慧"]: _rule("人工智慧", ("人工智慧研習社", "人工智慧探索社", "人工智慧：協作知識交流社")),
    EX["value/資料科學"]: _rule("資料科學", ("資料科學研習社", "資料科學探索社", "資料科學：協作知識交流社")),
    EX["value/網路安全"]: _rule("網路安全", ("網路安全研習社", "網路安全探索社", "網路安全：協作知識交流社")),
    EX["value/音樂"]: _rule("音樂", ("音樂欣賞社", "音樂創作社", "音樂：協作知識交流社")),
    EX["value/攝影"]: _rule("攝影", ("攝影欣賞社", "攝影探索社", "攝影：協作知識交流社")),
    EX["value/運動"]: _rule("運動", ("運動交流社", "運動探索社", "運動：協作知識交流社")),
})


def _research_rule(stem: str) -> NamingRule:
    titles = (f"{stem}研究團隊", f"{stem}探索研究團隊", f"{stem}：協作方法研究團隊")
    return NamingRule(titles, stem, QUALIFIERS, RESEARCH_FOCUSES, RESEARCH_FORMS)


COMMUNITY_RULES = MappingProxyType({
    EX["研究團隊"]: MappingProxyType({theme: _research_rule(rule.stem)
                                    for theme, rule in INTEREST_RULES.items()}),
    EX["興趣社團"]: INTEREST_RULES,
})
NEUTRAL_RULES = MappingProxyType({
    EX["研究團隊"]: _research_rule("探索交流"),
    EX["興趣社團"]: _rule("探索交流", ("探索交流社", "探索交流同好社", "探索交流：協作知識交流社")),
})


def rules_for_community(graph: Graph, community: Node) -> tuple[NamingRule, ...]:
    types = list(graph.objects(community, COMMUNITY_TYPE))
    kind = types[0] if len(types) == 1 else None
    if not isinstance(kind, URIRef) or kind not in COMMUNITY_RULES:
        raise ValueError(f"Generated community name requires exactly one supported type: {community}")
    catalog = COMMUNITY_RULES[kind]
    rules = []
    for theme in sorted(set(graph.objects(community, THEME)), key=str):
        if not isinstance(theme, URIRef) or theme not in catalog:
            raise ValueError(f"Generated community name requires supported recorded themes: {community}")
        rules.append(catalog[theme])
    return tuple(rules) if rules else (NEUTRAL_RULES[kind],)


def assign_community_names(graph: Graph, communities: list[URIRef]) -> None:
    names = UniqueNames()
    for community in communities:
        rules = rules_for_community(graph, community)
        graph.set((community, FOAF.name, Literal(names.allocate(rules))))


def naming_resources() -> dict:
    catalog = {f"{kind}|{theme}": rule for kind, rules in COMMUNITY_RULES.items()
               for theme, rule in rules.items()}
    catalog.update({f"{kind}|neutral": rule for kind, rule in NEUTRAL_RULES.items()})
    return {"communities": resource_metadata(RESOURCE_VERSION, catalog)}
