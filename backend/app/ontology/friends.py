"""Read explicit friendship facts as unique symmetric person relationships."""
from ..vocabulary import FOAF, FRIEND_OF
from .undirected import undirected_relationships


def friend_relationships(graph, people):
    return undirected_relationships(
        graph, people, FRIEND_OF, "好友", FOAF.knows, "相識（foaf:knows）")
