"""Versioned Schema and standard RDFS results for research jobs."""
import hashlib
import json
from pathlib import Path

import owlrl
import rdflib
from owlrl import DeductiveClosure, RDFS_Semantics
from rdflib import Graph, URIRef
from rdflib.namespace import RDF

from ..generation import vocabulary as v
from ..formal_contexts.comparison import fixed_context_comparison
from ..validation.checks import ATTRIBUTES, RELATIONS, validate

SCHEMA_DIRECTORY = Path(__file__).parent
# Keep RDFLib's process-wide datatype converters intact during background jobs.
ENGINE_SETTINGS = {"axiomatic_triples": True, "datatype_axioms": True,
                   "improved_datatypes": False, "rdfs_closure": True}
ENGINE = {"name": "owlrl.RDFS_Semantics", "version": owlrl.__version__,
          "rdflib_version": rdflib.__version__, "settings": ENGINE_SETTINGS}
DOMAIN_TYPES = frozenset((v.FOAF.Person, v.FOAF.Group, v.AIISO.Course, v.STUDENT, v.TEACHER))
DOMAIN_PREDICATES = frozenset((*ATTRIBUTES, *RELATIONS, v.FOAF.name, v.FOAF.knows,
                               v.EX.sharedParticipationWith, v.EX.socialRelationshipWith,
                               v.EX.biologicalKinshipWith, v.EX.personRelation))
WHITELIST = {"predicates": sorted(map(str, DOMAIN_PREDICATES)),
             "rdf_types": sorted(map(str, DOMAIN_TYPES))}


class InferenceCancelled(Exception):
    """Raised when a background job is cancelled during closure expansion."""


def expand(graph, cancel_event=None):
    if cancel_event is not None and cancel_event.is_set():
        raise InferenceCancelled()
    closure_class = RDFS_Semantics
    if cancel_event is not None:
        class CancellableRdfsSemantics(RDFS_Semantics):
            def rules(self, triple, cycle_num):
                if cancel_event.is_set():
                    raise InferenceCancelled()
                super().rules(triple, cycle_num)

        closure_class = CancellableRdfsSemantics
    DeductiveClosure(closure_class, **ENGINE_SETTINGS).expand(graph)
    if cancel_event is not None and cancel_event.is_set():
        raise InferenceCancelled()
    return graph


def schemas():
    for manifest in sorted(SCHEMA_DIRECTORY.glob("standard-rdfs-v*.json")):
        turtle = manifest.with_suffix(".ttl").read_bytes()
        metadata = json.loads(manifest.read_text(encoding="utf-8"))
        yield {**metadata, "sha256": hashlib.sha256(turtle).hexdigest()}, turtle


def schema_for(identifier, version):
    for metadata, turtle in schemas():
        if (metadata["id"], metadata["version"]) == (identifier, version):
            return metadata, turtle
    raise FileNotFoundError(version)


def same_inference_schema(current, saved):
    if not isinstance(saved, dict):
        return False
    # Vocabulary translations are display metadata. Match the Turtle hash and axiom metadata.
    current_inputs = {key: value for key, value in current.items() if key != "vocabulary"}
    saved_inputs = {key: value for key, value in saved.items() if key != "vocabulary"}
    return current_inputs == saved_inputs


def _domain_triples(triples, whitelist):
    predicates = set(map(URIRef, whitelist["predicates"]))
    rdf_types = set(map(URIRef, whitelist["rdf_types"]))
    for triple in triples:
        _, predicate, value = triple
        if (value in rdf_types if predicate == RDF.type else predicate in predicates):
            yield triple


def compare_domain_contexts(whitelist, **stage_deltas):
    stages = {}
    previous = Graph()
    for name, delta in stage_deltas.items():
        domain = Graph()
        domain += previous
        domain += _domain_triples(delta, whitelist)
        stages[name] = previous = domain
    return fixed_context_comparison(stages)


def _triple_rows(triples, source, whitelist=None):
    if whitelist is not None:
        triples = _domain_triples(triples, whitelist)
    rows = []
    for subject, predicate, value in triples:
        triple = tuple(term.n3() for term in (subject, predicate, value))
        rows.append({"triple": list(triple), "source": source})
    return sorted(rows, key=lambda row: row["triple"])


def _closure_rows(raw, schema, added):
    raw_rows = _triple_rows(raw, "raw")
    schema_rows = _triple_rows(schema - raw, "schema")
    inferred_rows = _triple_rows(added, "standard-rdfs")
    return sorted(raw_rows + schema_rows + inferred_rows, key=lambda row: row["triple"])


def infer(raw_turtle, schema_turtle, data_base_iri, whitelist=None, cancel_event=None):
    if cancel_event is not None and cancel_event.is_set():
        raise InferenceCancelled()
    whitelist = WHITELIST if whitelist is None else whitelist
    raw = Graph().parse(data=raw_turtle, format="turtle", publicID=data_base_iri)
    findings = validate(raw)
    schema = Graph().parse(data=schema_turtle, format="turtle")
    base = raw + schema
    closure = raw + schema
    expand(closure, cancel_event)
    added = closure - base
    s0 = _triple_rows(raw, "raw", whitelist)
    new_facts = _triple_rows(added, "standard-rdfs", whitelist)
    statistics = {
        "S0": {"raw_triples": len(raw), "domain_facts": len(s0)},
        "S1": {"domain_facts": len(s0) + len(new_facts), "domain_added": len(new_facts),
               "closure_triples": len(closure), "inferred_triples": len(added)},
    }
    return {
        "raw_turtle": raw_turtle.decode("utf-8"),
        "schema_turtle": schema_turtle.decode("utf-8"),
        "validation": {"issues": findings, "passed": not any(
            issue["severity"] == "error" for issue in findings)},
        "statistics": statistics,
        "comparison": compare_domain_contexts(whitelist, S0=raw, S1=added),
        "stages": {
            "S0": {"facts": s0, "triples": _triple_rows(raw, "raw")},
            "S1": {"facts": s0 + new_facts,
                   "triples": _closure_rows(raw, schema, added)},
        },
        "inferred_turtle": added.serialize(format="turtle"),
    }
