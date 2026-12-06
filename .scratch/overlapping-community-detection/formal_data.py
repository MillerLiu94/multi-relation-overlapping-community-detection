"""Build deterministic RDF cases and paired dated interaction scenarios."""
import json
from itertools import combinations
from pathlib import Path

from rdflib import Graph, Literal, RDF, URIRef

from app.generation.vocabulary import AIISO, BLOOD_RELATED_TO, EX, FOAF, STUDENT
from app.ontology.friends import FRIEND_OF

FIXTURE = Path(__file__).resolve().parents[2] / "backend" / "tests" / "fixtures"
PEOPLE = "https://example.org/formal/"


def build_dataset(store, identifier, group_sizes, overlap, seed):
    graph = Graph().parse(FIXTURE / "aecommunity.ttl")
    study = "https://example.org/ae-community/"
    for person in list(graph.subjects(RDF.type, FOAF.Person)):
        graph.remove((person, None, None))
    for subject in list(graph.subjects()):
        if str(subject).startswith(study):
            graph.remove((subject, None, None))
    if len(group_sizes) != 2:
        raise ValueError("formal cases currently require two expected communities")
    total = sum(group_sizes) - overlap
    people = [URIRef(f"{PEOPLE}{seed}/person/{i:03d}") for i in range(total)]
    groups = [people[:group_sizes[0]], people[group_sizes[0] - overlap:]]
    for index, person in enumerate(people):
        graph.add((person, RDF.type, FOAF.Person))
        graph.add((person, RDF.type, STUDENT))
        graph.add((person, FOAF.name, Literal(f"Formal {seed} Person {index:03d}")))
    for index, members in enumerate(groups):
        course, club = URIRef(f"{PEOPLE}{seed}/course/{index}"), URIRef(f"{PEOPLE}{seed}/club/{index}")
        graph.add((course, RDF.type, AIISO.Course))
        graph.add((club, RDF.type, FOAF.Group))
        for person in members:
            graph.add((person, EX.enrolledIn, course))
            graph.add((club, FOAF.member, person))
    left = [person for person in groups[0] if person not in groups[1]]
    right = [person for person in groups[1] if person not in groups[0]]
    bridges = list(zip(left[:2], right[:2]))
    for group in groups:
        for index, first in enumerate(group):
            for second in group[index + 1:]:
                graph.add((first, FRIEND_OF, second))
                graph.add((first, BLOOD_RELATED_TO, second))
    for first, second in bridges:
        graph.add((first, FRIEND_OF, second))
    store.directory.mkdir(parents=True, exist_ok=True)
    turtle = graph.serialize(format="turtle").rstrip() + "\n"
    (store.directory / f"{identifier}.ttl").write_text(turtle, encoding="utf-8", newline="\r\n")
    metadata = {"id": identifier, "created_at": "2026-11-29T00:00:00+00:00",
                "generation_status": {"friends": "generated", "blood": "generated"},
                "synthetic_case": {"seed": seed, "group_sizes": group_sizes, "overlap": overlap}}
    (store.directory / f"{identifier}.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return [[str(person) for person in group] for group in groups], bridges


def build_events(groups, bridges, balanced):
    pair_counts = [(pair, 2 if balanced else 5)
                   for group in groups for pair in combinations(group, 2)]
    pair_counts.extend((pair, 4 if balanced else 1) for pair in bridges)
    return _dated_events(pair_counts)


def build_balanced_events(turtle):
    """Give each observed R3 pair two events, independently of expected communities."""
    graph = Graph().parse(turtle, format="turtle")
    pairs = {tuple(sorted((first, second))) for first, second in graph.subject_objects(FRIEND_OF)
             if first != second}
    return _dated_events((pair, 2) for pair in sorted(pairs))


def _dated_events(pair_counts):
    events, serial = [], 0
    for (first, second), count in pair_counts:
        for _ in range(count):
            events.append({"people": [str(first), str(second)], "date": f"2026-01-{serial % 28 + 1:02d}", "primary_type": "R3"})
            serial += 1
    return events
