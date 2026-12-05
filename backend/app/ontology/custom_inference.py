"""Three-stage RDFS inference with one frozen shared-participation rule pass."""
from rdflib import Graph

from ..validation.checks import validate
from . import custom_rules_v1, custom_rules_v2, standard_rdfs

RULES = {rule.RULE_VERSION: rule for rule in (custom_rules_v1, custom_rules_v2)}
LATEST_RULE_VERSION = custom_rules_v2.RULE_VERSION


def _copy(graph):
    result = Graph()
    for triple in graph:
        result.add(triple)
    return result


def _rows(*groups):
    rows = [row for group in groups for row in group]
    return sorted(rows, key=lambda row: row["triple"])


def _check_cancel(cancel_event):
    if cancel_event is not None and cancel_event.is_set():
        raise standard_rdfs.InferenceCancelled()


def infer(raw_turtle, schema_turtle, data_base_iri, whitelist=None, cancel_event=None,
          rule_version=LATEST_RULE_VERSION):
    """Run S0 → standard RDFS S1 → custom rules → standard RDFS S2."""
    _check_cancel(cancel_event)
    whitelist = standard_rdfs.WHITELIST if whitelist is None else whitelist
    raw = Graph().parse(data=raw_turtle, format="turtle", publicID=data_base_iri)
    findings = validate(raw)
    schema = Graph().parse(data=schema_turtle, format="turtle")
    first_base = raw + schema
    first = _copy(first_base)
    standard_rdfs.expand(first, cancel_event)
    standard_added = first - first_base

    _check_cancel(cancel_event)
    rule_triples, relationships = RULES[rule_version].derive(first)
    after_rules = _copy(first)
    for triple in rule_triples:
        after_rules.add(triple)
    custom_added = after_rules - first

    second = _copy(after_rules)
    standard_rdfs.expand(second, cancel_event)
    post_added = second - after_rules
    _check_cancel(cancel_event)

    s0_facts = standard_rdfs._triple_rows(raw, "raw", whitelist)
    standard_facts = standard_rdfs._triple_rows(standard_added, "standard-rdfs", whitelist)
    custom_facts = standard_rdfs._triple_rows(custom_added, "custom-rules", whitelist)
    post_facts = standard_rdfs._triple_rows(post_added, "post-rules-rdfs", whitelist)
    s1_facts = _rows(s0_facts, standard_facts)
    s2_facts = _rows(s1_facts, custom_facts, post_facts)
    schema_rows = standard_rdfs._triple_rows(schema - raw, "schema")
    s2_triples = _rows(
        standard_rdfs._triple_rows(raw, "raw"), schema_rows,
        standard_rdfs._triple_rows(standard_added, "standard-rdfs"),
        standard_rdfs._triple_rows(custom_added, "custom-rules"),
        standard_rdfs._triple_rows(post_added, "post-rules-rdfs"))

    counts = {rule: sum(row["rule"] == rule for row in relationships) for rule in ("R1", "R2")}
    statistics = {
        "S0": {"raw_triples": len(raw), "domain_facts": len(s0_facts)},
        "S1": {"domain_facts": len(s1_facts), "domain_added": len(standard_facts),
               "closure_triples": len(first), "inferred_triples": len(standard_added)},
        "S2": {"domain_facts": len(s2_facts), "domain_added": len(s2_facts) - len(s1_facts),
               "closure_triples": len(second), "custom_rule_triples": len(custom_added),
               "post_rules_inferred_triples": len(post_added),
               "inferred_triples": len(second - first), "relationship_counts": counts},
    }
    return {
        "raw_turtle": raw_turtle.decode("utf-8"),
        "schema_turtle": schema_turtle.decode("utf-8"),
        "validation": {"issues": findings, "passed": not any(
            issue["severity"] == "error" for issue in findings)},
        "statistics": statistics,
        "comparison": standard_rdfs.compare_domain_contexts(
            whitelist, S0=raw, S1=standard_added, S2=custom_added + post_added),
        "stages": {
            "S0": {"facts": s0_facts, "triples": standard_rdfs._triple_rows(raw, "raw")},
            "S1": {"facts": s1_facts,
                   "triples": standard_rdfs._closure_rows(raw, schema, standard_added)},
            "S2": {"facts": s2_facts, "triples": s2_triples},
        },
        "rule_relationships": relationships,
        "inferred_turtle": standard_added.serialize(format="turtle"),
        "custom_rules_turtle": custom_added.serialize(format="turtle"),
        "post_rules_inferred_turtle": post_added.serialize(format="turtle"),
    }
