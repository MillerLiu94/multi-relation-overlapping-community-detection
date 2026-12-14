"""Frozen synthetic community catalog; changes require a resource version bump."""
from types import MappingProxyType

from rdflib import Graph, Literal, URIRef
from rdflib.term import Node

from .naming import NamingRule, UniqueNames, resource_metadata
from .vocabulary import COMMUNITY_TYPE, EX, FOAF, THEME

RESOURCE_VERSION = "synthetic-community-names-v3"
TOPICS = ("入門學習", "進階學習", "實作交流", "經驗分享", "主題探索", "同好交流",
          "創作分享", "生活應用", "作品欣賞", "技巧交流", "主題討論", "跨域交流",
          "共同學習", "成果分享", "興趣探索", "技能練習", "入門體驗", "進階練習",
          "合作創作", "知識分享", "創意交流", "活動交流", "實作體驗", "專題交流")
FORMS = ("社", "同好會", "社群")
RESEARCH_TOPICS = ("基礎理論", "應用技術", "方法驗證", "模型設計", "系統開發", "實驗設計",
                   "資料分析", "案例分析", "跨域應用", "專題實作", "技術整合", "創新應用",
                   "理論驗證", "方法比較", "工具開發", "實務應用", "問題分析", "成果應用",
                   "文獻分析", "趨勢分析", "專案合作", "技術評估", "應用設計", "議題探討")
RESEARCH_FORMS = ("研究團隊", "研究小組", "專題小組")


def _rule(stem: str, titles: tuple[str, ...]) -> NamingRule:
    return NamingRule(titles, stem, TOPICS, FORMS)


INTEREST_RULES = MappingProxyType({
    EX["value/人工智慧"]: _rule("人工智慧", ("人工智慧研習社", "人工智慧探索社", "人工智慧入門學習社")),
    EX["value/資料科學"]: _rule("資料科學", ("資料科學研習社", "資料科學探索社", "資料科學入門學習社")),
    EX["value/網路安全"]: _rule("網路安全", ("網路安全研習社", "網路安全探索社", "網路安全入門學習社")),
    EX["value/音樂"]: _rule("音樂", ("音樂欣賞社", "音樂創作社", "音樂入門學習社")),
    EX["value/攝影"]: _rule("攝影", ("攝影欣賞社", "攝影探索社", "攝影入門學習社")),
    EX["value/運動"]: _rule("運動", ("運動交流社", "運動探索社", "運動入門學習社")),
})


def _research_rule(stem: str) -> NamingRule:
    titles = (f"{stem}研究團隊", f"{stem}探索研究團隊", f"{stem}基礎理論研究團隊")
    return NamingRule(titles, stem, RESEARCH_TOPICS, RESEARCH_FORMS)


COMMUNITY_RULES = MappingProxyType({
    EX["研究團隊"]: MappingProxyType({theme: _research_rule(rule.stem)
                                    for theme, rule in INTEREST_RULES.items()}),
    EX["興趣社團"]: INTEREST_RULES,
})
NEUTRAL_RULES = MappingProxyType({
    EX["研究團隊"]: _research_rule("探索交流"),
    EX["興趣社團"]: _rule("探索交流", ("探索交流社", "探索交流同好社", "探索交流入門學習社")),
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
