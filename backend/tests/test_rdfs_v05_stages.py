"""T01-T06 stage checks read straight from the saved acceptance fixture."""
import json
from pathlib import Path

from rdflib import RDF
from rdflib.namespace import FOAF

from tests.test_rdfs_v05_fixture import (AIISO, CASE, EX, REL, materialize_rdfs,
                                         shared_relationships, triples)

FIXTURE = Path(__file__).parent / "fixtures" / "rdfs-v05"
PREFIXES = {"ex": EX, "foaf": FOAF, "aiiso": AIISO, "rdf": RDF, "rel": REL}


def parse_fact(text: str) -> tuple:
    """Turn a `subject predicate object` line into a namespaced triple."""
    subject, predicate, target = text.split()

    def term(token: str):
        prefix, separator, local = token.partition(":")
        return PREFIXES[prefix][local] if separator else CASE[token]

    return term(subject), term(predicate), term(target)


def stage_graphs() -> dict[str, set[tuple]]:
    first = materialize_rdfs(triples("raw.ttl") | triples("schema-v0.5.ttl"))
    custom, _ = shared_relationships(first)
    second = materialize_rdfs(first | custom)
    return {"standard_rdfs": first, "custom_rules": custom, "post_rules_rdfs": second}


def test_stage_contracts_hold_on_recomputed_stages():
    expected = json.loads((FIXTURE / "expected-results.json").read_text(encoding="utf-8"))
    contracts = {stage_id: contract for stage_id, contract in expected.items()
                 if isinstance(contract, dict) and "stage" in contract}
    graphs = stage_graphs()
    assert set(graphs) == {contract["stage"] for contract in contracts.values()}

    for stage_id, contract in contracts.items():
        graph = graphs[contract["stage"]]
        for fact in contract.get("required", []):
            assert parse_fact(fact) in graph, f"{stage_id} missing {fact}"
        for fact in contract.get("forbidden", []):
            assert parse_fact(fact) not in graph, f"{stage_id} must not hold {fact}"

    last = contracts[max(contracts)]
    not_recounted = parse_fact(last["not_recounted"])
    assert not_recounted in graphs["post_rules_rdfs"]
    assert not_recounted not in graphs["post_rules_rdfs"] - graphs["standard_rdfs"]
