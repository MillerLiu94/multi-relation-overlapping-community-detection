import json
from collections import Counter
from fractions import Fraction
from pathlib import Path
from shutil import copyfile

import pytest
from rdflib import Graph, RDF, Namespace, URIRef
from rdflib.namespace import FOAF

from app.datasets.store import DatasetStore
from app.relationship_analysis.distance import reciprocal_weighted_distance
from app.relationship_analysis.weights import DEFAULT_WEIGHTS

FIXTURES = Path(__file__).parent / "fixtures"
EX = Namespace("https://example.org/national-science/")
REL = Namespace("http://purl.org/vocab/relationship/")


def test_aecommunity_fixture_loads_with_people_and_reference_results(tmp_path):
    for extension in ("ttl", "json"):
        copyfile(FIXTURES / f"aecommunity.{extension}", tmp_path / f"aecommunity.{extension}")

    graph, metadata = DatasetStore(tmp_path).load("aecommunity")
    reference = json.loads(
        (FIXTURES / "aecommunity.expected.json").read_text(encoding="utf-8"))
    people = {
        str(graph.value(person, FOAF.name)): str(person)
        for person in graph.subjects(RDF.type, FOAF.Person)
        if graph.value(person, FOAF.name) is not None
    }

    assert metadata["id"] == "aecommunity"
    assert people == reference["people"]
    memberships = Counter(name for group in reference["communities"] for name in group)
    assert set(memberships) == set(people)
    assert sorted(name for name, count in memberships.items() if count > 1) == reference[
        "overlapping_members"]


def relation_types(graph, first, second):
    """Derive the R1-R4 relation types one pair holds in the raw fixture."""
    courses = {course for _, _, course in graph.triples((first, EX.enrolledIn, None))}
    courses &= {course for _, _, course in graph.triples((second, EX.enrolledIn, None))}
    groups = {group for group, _, _ in graph.triples((None, FOAF.member, first))}
    groups &= {group for group, _, _ in graph.triples((None, FOAF.member, second))}
    kinds = set()
    if courses:
        kinds.add("R1")
    if groups:
        kinds.add("R2")
    if (first, REL.friendOf, second) in graph or (second, REL.friendOf, first) in graph:
        kinds.add("R3")
    if (first, EX.bloodRelatedTo, second) in graph or (second, EX.bloodRelatedTo, first) in graph:
        kinds.add("R4")
    return kinds


def test_expected_weights_and_distances_match_fixture_relations():
    reference = json.loads(
        (FIXTURES / "aecommunity.expected.json").read_text(encoding="utf-8"))
    graph = Graph().parse(FIXTURES / "aecommunity.ttl", format="turtle")
    profile = reference["weight_profile"]
    assert profile == DEFAULT_WEIGHTS

    people = {name: URIRef(uri) for name, uri in reference["people"].items()}
    for row in reference["relationships"]:
        first, second = (people[name] for name in row["pair"])
        assert relation_types(graph, first, second) == set(row["types"]), row["pair"]
        assert row["weight_sum"] == sum(profile[kind] for kind in row["types"])
        expected = reciprocal_weighted_distance([(profile[kind], 1) for kind in row["types"]])
        assert float(Fraction(row["distance"])) == pytest.approx(expected)
