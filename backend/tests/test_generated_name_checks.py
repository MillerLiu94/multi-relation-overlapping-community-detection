"""New-generation checks inspect RDF without changing legacy validation."""
import pytest
from rdflib import Graph, Literal, RDF

from app.generation.name_checks import validate_generated_names
from app.generation.vocabulary import AIISO, EX, FIELD, FOAF


def course_graph(names, fields=("人工智慧",)):
    graph = Graph()
    for index, name in enumerate(names):
        entity = EX[f"course/{index}"]
        graph.add((entity, RDF.type, AIISO.Course))
        graph.add((entity, FOAF.name, Literal(name)))
        for field in fields:
            graph.add((entity, FIELD, EX[f"value/{field}"]))
    return graph


@pytest.mark.parametrize("names,fields", [
    (("人工智慧導論", "人工智慧導論"), ("人工智慧",)),
    (("音樂欣賞導論",), ("人工智慧",)),
    (("人工智慧導論",), ()),
    (("綜合研習課程",), ("人工智慧",)),
    (("課程 0001",), ("人工智慧",)),
    (("",), ()),
])
def test_new_generation_rejects_duplicate_mismatched_or_non_neutral_names(names, fields):
    with pytest.raises(ValueError, match="name"):
        validate_generated_names(course_graph(names, fields))


@pytest.mark.parametrize("names,fields", [
    (("人工智慧導論", "人工智慧：基礎概念探究"), ("人工智慧",)),
    (("音樂欣賞導論",), ("人工智慧", "音樂")),
    (("綜合研習課程", "綜合研習：基礎概念探究"), ()),
])
def test_new_generation_accepts_recorded_field_or_neutral_course_names(names, fields):
    graph = course_graph(names, fields)
    assert validate_generated_names(graph) is None


@pytest.mark.parametrize("values", [(), (Literal("人工智慧導論"), Literal("人工智慧應用實務")),
                                    (EX["人工智慧導論"],)])
def test_new_generation_requires_exactly_one_literal_name(values):
    graph = course_graph(("人工智慧導論",))
    graph.remove((EX["course/0"], FOAF.name, None))
    for name in values:
        graph.add((EX["course/0"], FOAF.name, name))
    with pytest.raises(ValueError, match="name"):
        validate_generated_names(graph)
