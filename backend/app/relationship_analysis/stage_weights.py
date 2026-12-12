"""Project a single completed inference stage onto the formal R1–R4 weights."""
from collections import defaultdict

from rdflib import Graph, URIRef

from ..generation.vocabulary import AIISO, FOAF
from ..ontology import inference_jobs
from ..validation.history import read_snapshot_metadata
from .catalog import ASSERTED_TYPES, RELATION_TYPES
from .sources import recorded_coverage, relationship_issue, typed_uris, validated_participation
from .stage_evidence import STAGES, StageEvidence, job_people
from .weights import EXAMPLE

FORMAL_PREDICATES = {predicate: kind for kind, (_, predicate) in RELATION_TYPES.items()}
VALIDATED_PREDICATES = {**ASSERTED_TYPES, **FORMAL_PREDICATES}
EMPTY_RELATION = {
    "fact_status": "not_acquired", "counted": False, "weight": 0,
    "facts": [], "shared_entities": [], "supporting_facts": [],
}


def _endpoint_issue(first, second, stage_people):
    if first not in stage_people or second not in stage_people:
        return "invalid_endpoint", "排除端點不是本階段有效人物的事實。"
    if first == second:
        return "self_relation", "排除人物與自身的關係。"
    return None


def _pair_facts(graph, roster, stage_people, issues):
    pairs = defaultdict(lambda: defaultdict(list))
    for predicate, kind in VALIDATED_PREDICATES.items():
        for first, second in graph.subject_objects(predicate):
            triple = first, predicate, second
            problem = _endpoint_issue(first, second, stage_people)
            if problem:
                issues.append(relationship_issue(triple, *problem, [kind]))
            if (predicate in FORMAL_PREDICATES and first != second
                    and first in roster and second in roster):
                pairs[tuple(sorted((first, second)))][kind].append(triple)
    return pairs


def _pair_weights(pair, relations, stage_people, participation, evidence, issues):
    relationships = dict.fromkeys(RELATION_TYPES, EMPTY_RELATION)
    valid_endpoints = all(person in stage_people for person in pair)
    for kind, triples in relations.items():
        counted = valid_endpoints
        entities, support = [], []
        if valid_endpoints:
            support = evidence.subproperty_facts(triples)
            if kind in ("R1", "R2"):
                entities, participation_facts = evidence.shared_facts(kind, pair, participation)
                support.extend(participation_facts)
                counted = bool(entities)
                if not counted:
                    issues.extend(relationship_issue(
                        triple, "missing_evidence", "排除缺少有效修課或成員證據的共同關係。", [kind],
                    ) for triple in triples)
            elif kind == "R4":
                support.extend(evidence.kinship_facts(pair))
        relationships[kind] = {
            "fact_status": "acquired",
            "counted": counted,
            "weight": EXAMPLE["weights"][kind] if counted else 0,
            "facts": evidence.facts(triples),
            "shared_entities": entities,
            "supporting_facts": evidence.facts(support),
        }
    return {"people": list(map(str, pair)), "relationships": relationships,
            "total_weight": sum(row["weight"] for row in relationships.values())}


def stage_weights(store, dataset_id, job_id, stage, person_ids=None, include_all_pairs=False):
    job = inference_jobs.read_job(store, dataset_id, job_id)
    result = inference_jobs.read_result(store, dataset_id, job_id)
    stages = {name: result["stages"][name] for name in STAGES if name in result["stages"]
              and (name != "S2" or job["mode"] == "rdfs-with-custom-rules")}
    if stage not in stages:
        raise ValueError(f"此推論工作沒有可用的 {stage} 階段。")

    raw = Graph()
    if result.get("raw_turtle") and any(saved.get("triples") is None for saved in stages.values()):
        raw.parse(data=result["raw_turtle"], format="turtle", publicID=job.get("data_base_iri"))
    people = job_people(stages, raw)
    requested_pair = None
    if person_ids is not None:
        if len(set(person_ids)) != 2 or len(person_ids) != 2 or not all(uri in people for uri in person_ids):
            raise ValueError("請指定此推論工作中的兩個不同人物 URI。")
        requested_pair = tuple(sorted(map(URIRef, person_ids)))

    evidence = StageEvidence(stages, stage, raw, result.get("schema_turtle"))
    declared_people = typed_uris(evidence.graph, FOAF.Person)
    courses = typed_uris(evidence.graph, AIISO.Course)
    groups = typed_uris(evidence.graph, FOAF.Group)
    overlapping = (declared_people & (courses | groups)) | (courses & groups)
    stage_people = declared_people - overlapping
    issues = []
    participation = validated_participation(evidence.graph, stage_people, issues, overlapping)
    pair_facts = _pair_facts(evidence.graph, set(map(URIRef, people)), stage_people, issues)
    if requested_pair is not None:
        # Also return a zero row for a requested pair with no saved relationship facts.
        pair_facts.setdefault(requested_pair, {})
    pairs = [_pair_weights(pair, relations, stage_people, participation, evidence, issues)
             for pair, relations in sorted(pair_facts.items())]
    all_pairs = pairs
    if requested_pair is not None:
        requested_uris = list(map(str, requested_pair))
        pairs = [row for row in pairs if row["people"] == requested_uris]
    metadata = read_snapshot_metadata(store, dataset_id, job["data_version"])
    coverage = recorded_coverage(metadata or {})

    response = {
        "dataset_id": dataset_id, "job_id": job_id, "data_version": job["data_version"],
        "schema_id": job.get("schema_id"), "schema_version": job.get("schema_version"),
        "rule_version": job.get("rule_version"),
        "stage": stage, "available_stages": list(stages),
        "people": list(people.values()),
        "relation_types": {kind: {"label": label, "property": str(predicate)}
                           for kind, (label, predicate) in RELATION_TYPES.items()},
        "weight_profile": EXAMPLE,
        "coverage": coverage, "coverage_complete": all(status == "complete" for status in coverage.values()),
        "issues": sorted(issues, key=lambda issue: (issue["predicate"], issue["subject"], issue["object"])),
        "pairs": pairs,
    }
    if include_all_pairs:
        response["_all_pairs"] = all_pairs
    return response
