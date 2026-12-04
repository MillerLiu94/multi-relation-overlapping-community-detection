"""Versioned Schema and standard RDFS results for research jobs."""
import hashlib
import json
from pathlib import Path

import owlrl
import rdflib
from owlrl import DeductiveClosure, RDFS_Semantics
from rdflib import Graph
from rdflib.namespace import RDF

from ..generation import vocabulary as v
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
WHITELIST = {"predicates": sorted(map(str, DOMAIN_PREDICATES | {RDF.type})),
             "rdf_types": sorted(map(str, DOMAIN_TYPES))}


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


def _domain_facts(triples, source):
    return [{"triple": list(triple), "source": source} for triple in sorted(
        tuple(term.n3() for term in (subject, predicate, value))
        for subject, predicate, value in triples
        if predicate in DOMAIN_PREDICATES or (predicate == RDF.type and value in DOMAIN_TYPES)
    )]


def infer(raw_turtle, schema_turtle, data_base_iri):
    raw = Graph().parse(data=raw_turtle, format="turtle", publicID=data_base_iri)
    findings = validate(raw)
    schema = Graph().parse(data=schema_turtle, format="turtle")
    closure = raw + schema
    DeductiveClosure(RDFS_Semantics, **ENGINE_SETTINGS).expand(closure)
    added = closure - raw - schema
    s0 = _domain_facts(raw, "raw")
    new_facts = _domain_facts(added, "standard-rdfs")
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
        "stages": {"S0": {"facts": s0}, "S1": {"facts": s0 + new_facts}},
        "inferred_turtle": added.serialize(format="turtle"),
    }
