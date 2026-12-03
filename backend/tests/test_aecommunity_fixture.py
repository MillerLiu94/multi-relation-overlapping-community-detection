import json
from collections import Counter
from pathlib import Path
from shutil import copyfile

from rdflib import RDF
from rdflib.namespace import FOAF

from app.datasets.store import DatasetStore

FIXTURES = Path(__file__).parent / "fixtures"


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
