"""Shared participation rules for RDF resources, including blank nodes."""
from rdflib import BNode, URIRef

from .custom_rules_v1 import _derive

RULE_VERSION = "shared-participation-v2"


def _rdf_resources(terms):
    return {term for term in terms if isinstance(term, (URIRef, BNode))}


def derive(graph):
    return _derive(graph, _rdf_resources)
