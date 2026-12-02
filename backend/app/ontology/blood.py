"""Read explicit blood-related facts as unique symmetric person relationships."""
from ..generation.vocabulary import BLOOD_RELATED_TO, EX
from .undirected import undirected_relationships


def blood_relationships(graph, people):
    return undirected_relationships(
        graph, people, BLOOD_RELATED_TO, "血緣", EX.biologicalKinshipWith,
        "生物學親屬關係")
