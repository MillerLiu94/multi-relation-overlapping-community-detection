"""New community naming checks leave saved RDF validation independent."""
import pytest
from rdflib import Graph, Literal, RDF

from app.generation.name_checks import validate_generated_names
from app.generation.vocabulary import COMMUNITY, COMMUNITY_TYPE, EX, FOAF, THEME


def community_graph(names, themes=("人工智慧",), kind="興趣社團"):
    graph = Graph()
    for index, name in enumerate(names):
        entity = EX[f"community/{index}"]
        graph.add((entity, RDF.type, COMMUNITY))
        graph.add((entity, FOAF.name, Literal(name)))
        graph.add((entity, COMMUNITY_TYPE, EX[kind]))
        for theme in themes:
            graph.add((entity, THEME, EX[f"value/{theme}"]))
    return graph


@pytest.mark.parametrize("names,themes", [
    (("人工智慧研習社", "人工智慧研習社"), ("人工智慧",)),
    (("音樂欣賞社",), ("人工智慧",)),
    (("人工智慧研習社",), ()),
    (("探索交流社",), ("人工智慧",)),
    (("社團 0001",), ("人工智慧",)),
    (("",), ()),
])
def test_new_generation_rejects_invalid_community_names(names, themes):
    with pytest.raises(ValueError, match="name"):
        validate_generated_names(community_graph(names, themes))


@pytest.mark.parametrize("names,themes", [
    (("人工智慧研習社", "人工智慧：協作知識研習會"), ("人工智慧",)),
    (("音樂欣賞社",), ("人工智慧", "音樂")),
    (("探索交流社", "探索交流：協作知識研習會"), ()),
])
def test_new_generation_accepts_recorded_themes_and_neutral_names(names, themes):
    graph = community_graph(names, themes)
    # Person names remain outside kind-local naming checks, even if duplicated.
    for index in range(2):
        person = EX[f"person/{index}"]
        graph.add((person, RDF.type, FOAF.Person))
        graph.add((person, FOAF.name, Literal(names[0])))
    assert validate_generated_names(graph) is None


@pytest.mark.parametrize("values", [(), (Literal("人工智慧研習社"), Literal("人工智慧探索社")),
                                    (EX["人工智慧研習社"],)])
def test_new_communities_require_exactly_one_literal_name(values):
    graph = community_graph(("人工智慧研習社",))
    graph.remove((EX["community/0"], FOAF.name, None))
    for name in values:
        graph.add((EX["community/0"], FOAF.name, name))
    with pytest.raises(ValueError, match="name"):
        validate_generated_names(graph)


@pytest.mark.parametrize("name,themes,kind", [
    ("人工智慧研習社", ("人工智慧",), "研究團隊"),
    ("人工智慧研究團隊", ("人工智慧",), "興趣社團"),
    ("人工智慧：協作知識交流社", ("人工智慧",), "研究團隊"),
    ("人工智慧：協作方法研究小組", ("人工智慧",), "興趣社團"),
    ("探索交流社", (), "研究團隊"),
    ("探索交流研究團隊", (), "興趣社團"),
    ("音樂研究團隊", ("人工智慧",), "研究團隊"),
    ("人工智慧研究團隊", (), "研究團隊"),
    ("探索交流研究團隊", ("人工智慧",), "研究團隊"),
])
def test_new_generation_rejects_type_or_theme_mismatches(name, themes, kind):
    with pytest.raises(ValueError, match="name"):
        validate_generated_names(community_graph((name,), themes, kind))


@pytest.mark.parametrize("name,themes", [
    ("人工智慧研究團隊", ("人工智慧",)),
    ("音樂研究團隊", ("人工智慧", "音樂")),
    ("人工智慧：協作方法研究小組", ("人工智慧",)),
    ("探索交流研究團隊", ()),
    ("探索交流：協作方法研究協作團隊", ()),
])
def test_new_research_names_match_type_and_recorded_themes(name, themes):
    assert validate_generated_names(community_graph((name,), themes, "研究團隊")) is None


@pytest.mark.parametrize("types", [(), (EX["研究團隊"], EX["興趣社團"]),
                                   (EX["未支援類型"],), (Literal("興趣社團"),)])
def test_new_names_require_one_supported_recorded_community_type(types):
    graph = community_graph(("人工智慧研習社",))
    graph.remove((EX["community/0"], COMMUNITY_TYPE, None))
    for kind in types:
        graph.add((EX["community/0"], COMMUNITY_TYPE, kind))
    with pytest.raises(ValueError, match="name"):
        validate_generated_names(graph)
