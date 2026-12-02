"""Read explicit friendship facts as unique symmetric person relationships."""
from rdflib import URIRef

from ..generation.vocabulary import FOAF
from .undirected import undirected_relationships

FRIEND_OF = URIRef("http://purl.org/vocab/relationship/friendOf")


def friend_relationships(graph, people):
    return undirected_relationships(
        graph, people, FRIEND_OF, "好友", FOAF.knows, "相識（foaf:knows）")
