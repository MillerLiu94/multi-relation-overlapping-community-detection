"""Naming checks for new generation only; saved RDF uses legacy validation."""
from collections.abc import Callable

from rdflib import Graph, Literal, RDF, URIRef
from rdflib.term import Node

from .course_names import rules_for_fields
from .community_names import rules_for_community
from .naming import NamingRule
from ..vocabulary import AIISO, COMMUNITY, FIELD, FOAF


def validate_names(graph: Graph, kind: URIRef,
                   rules_for_entity: Callable[[Node], tuple[NamingRule, ...]]) -> None:
    """Check a newly named kind; other kinds can opt in with their own rules."""
    used = set()
    for entity in sorted(graph.subjects(RDF.type, kind), key=str):
        values = list(graph.objects(entity, FOAF.name))
        if len(values) != 1 or not isinstance(values[0], Literal):
            raise ValueError(f"Generated name must be exactly one literal: {entity}")
        name = str(values[0])
        if name in used:
            raise ValueError(f"Generated name must be unique within its kind: {name}")
        rules = rules_for_entity(entity)
        if not any(rule.accepts(name) for rule in rules):
            raise ValueError(f"Generated name does not match recorded attributes: {entity}: {name}")
        used.add(name)


def validate_generated_names(graph: Graph) -> None:
    validate_names(graph, AIISO.Course, lambda entity: rules_for_fields(graph.objects(entity, FIELD)))
    validate_names(graph, COMMUNITY, lambda entity: rules_for_community(graph, entity))
