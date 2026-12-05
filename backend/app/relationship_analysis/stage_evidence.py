"""Read retained stage facts with their original RDF direction and source."""
from functools import cache

from rdflib import BNode, Graph, RDF, RDFS, URIRef
from rdflib.util import from_n3

from ..generation.vocabulary import (
    BIOLOGICAL_PARENT_OF, BIOLOGICAL_SIBLING_OF, ENROLLED_IN, FOAF, STUDENT, TEACHER,
)

STAGES = ("S0", "S1", "S2")
PERSON_TYPES = (FOAF.Person, STUDENT, TEACHER)
PERSON_TYPE_TERMS = {kind.n3() for kind in PERSON_TYPES}
SOURCE_ORDER = {"raw": 0, "S0": 0, "schema": 1, "standard-rdfs": 2, "S1": 2,
                "custom-rules": 3, "post-rules-rdfs": 4, "S2": 4}


def saved_rows(stage):
    triples = stage.get("triples")
    return stage.get("facts", []) if triples is None else triples


def job_people(stages, raw):
    """Keep a fixed URI roster across all stages, including isolated people."""
    people = {str(person) for kind in PERSON_TYPES for person in raw.subjects(RDF.type, kind)
              if isinstance(person, URIRef)}
    labels = {str(person): str(label) for person, label in raw.subject_objects(FOAF.name)
              if isinstance(person, URIRef)}
    for stage in STAGES:
        for row in saved_rows(stages.get(stage, {})):
            subject, predicate, value = row["triple"]
            if not subject.startswith("<"):
                continue
            if predicate == RDF.type.n3() and value in PERSON_TYPE_TERMS:
                people.add(subject[1:-1])
            elif predicate == FOAF.name.n3():
                labels.setdefault(subject[1:-1], str(from_n3(value)))
    return {uri: {"id": uri, "label": labels.get(uri) or uri} for uri in sorted(people)}


def _earliest_sources(stages, stage):
    missing = {tuple(row["triple"]) for row in saved_rows(stages[stage]) if not row.get("source")}
    sources = {}
    for name in STAGES[:STAGES.index(stage) + 1]:
        if not missing:
            break
        for row in saved_rows(stages.get(name, {})):
            triple = tuple(row["triple"])
            if triple in missing:
                sources[triple] = row.get("source") or name
                missing.remove(triple)
    return sources


class StageEvidence:
    def __init__(self, stages, stage, raw, schema_turtle):
        self.graph = Graph()
        self.rows = {}
        parse = cache(from_n3)
        saved = stages[stage]
        earlier_sources = _earliest_sources(stages, stage)
        for row in saved_rows(saved):
            triple = tuple(map(parse, row["triple"]))
            source = row.get("source") or earlier_sources[tuple(row["triple"])]
            self._add(triple, row["triple"], source)
        if saved.get("triples") is None:
            self._restore_retained_inputs(raw, schema_turtle if stage != "S0" else "")
        self.lower_properties = {}

    def _add(self, triple, terms, source):
        self.graph.add(triple)
        self.rows[triple] = {"triple": terms, "source": source}

    def _restore_retained_inputs(self, raw, schema_turtle):
        # A domain-only archive can still retain the input Turtle separately.
        for triple in raw:
            if all(not isinstance(term, BNode) for term in triple):
                self._add(triple, [term.n3() for term in triple], "raw")
        if schema_turtle:
            schema = Graph().parse(data=schema_turtle, format="turtle")
            for triple in schema.triples((None, RDFS.subPropertyOf, None)):
                if triple not in self.rows:
                    self._add(triple, [term.n3() for term in triple], "schema")

    def facts(self, triples):
        return sorted((self.rows[triple] for triple in set(triples)), key=lambda row: row["triple"])

    def subproperty_facts(self, triples):
        supporting = []
        for triple in triples:
            source = self.rows[triple]["source"]
            if source in ("raw", "S0", "custom-rules", "schema"):
                continue
            subject, predicate, object_ = triple
            cutoff = SOURCE_ORDER.get(source, SOURCE_ORDER["S2"])
            key = predicate, cutoff
            if key not in self.lower_properties:
                self.lower_properties[key] = self._earlier_subproperties(predicate, cutoff)
            for lower in self.lower_properties[key]:
                candidate = subject, lower, object_
                if candidate in self.rows and self._source_order(candidate) <= cutoff:
                    supporting.append(candidate)
        return supporting

    def _source_order(self, triple):
        return SOURCE_ORDER.get(self.rows[triple]["source"], SOURCE_ORDER["S2"])

    def _earlier_subproperties(self, predicate, cutoff):
        seen, pending = {predicate}, [predicate]
        while pending:
            parent = pending.pop()
            for child in self.graph.subjects(RDFS.subPropertyOf, parent):
                if child not in seen and self._source_order((child, RDFS.subPropertyOf, parent)) <= cutoff:
                    seen.add(child)
                    pending.append(child)
        return seen - {predicate}

    def shared_facts(self, kind, pair, participation):
        first, second = pair
        if kind == "R1":
            shared = set(participation.objects(first, ENROLLED_IN))
            shared.intersection_update(participation.objects(second, ENROLLED_IN))
            triples = [(person, ENROLLED_IN, course) for course in shared for person in pair]
        else:
            shared = set(participation.subjects(FOAF.member, first))
            shared.intersection_update(participation.subjects(FOAF.member, second))
            triples = [(group, FOAF.member, person) for group in shared for person in pair]
        entities = [{"id": str(item), "label": str(self.graph.value(item, FOAF.name) or item)}
                    for item in sorted(shared)]
        return entities, triples

    def kinship_facts(self, pair):
        first, second = pair
        return [(subject, predicate, object_)
                for subject, object_ in ((first, second), (second, first))
                for predicate in (BIOLOGICAL_PARENT_OF, BIOLOGICAL_SIBLING_OF)
                if (subject, predicate, object_) in self.rows]
