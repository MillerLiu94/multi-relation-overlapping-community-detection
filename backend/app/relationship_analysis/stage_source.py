"""Load one completed inference job and expose lazily parsed stage views."""
from collections import defaultdict

from rdflib import Graph, URIRef

from ..generation.vocabulary import AIISO, FOAF
from ..ontology import inference_jobs
from ..validation.history import read_snapshot_metadata
from . import weights as weight_profiles
from .catalog import ASSERTED_TYPES, RELATION_TYPES
from .sources import recorded_coverage, relationship_issue, typed_uris, validated_participation
from .stage_evidence import STAGES, StageEvidence, job_people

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


def _pair_weights(pair, relations, stage_people, participation, evidence, issues, profile):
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
            "fact_status": "acquired", "counted": counted,
            "weight": profile["weights"][kind] if counted else 0,
            "facts": evidence.facts(triples), "shared_entities": entities,
            "supporting_facts": evidence.facts(support),
        }
    return {"people": list(map(str, pair)), "relationships": relationships,
            "total_weight": sum(row["weight"] for row in relationships.values())}


class StageView:
    """Cached evidence, issues, and pair weights for one inference stage."""

    def __init__(self, source, name):
        self.source = source
        self.name = name
        self._evidence = None
        self._rows = None
        self._issues = None

    @property
    def people(self):
        return self.source.people

    @property
    def evidence(self):
        if self._evidence is None:
            self._evidence = StageEvidence(
                self.source.stages, self.name, self.source._raw_for_evidence,
                self.source.result.get("schema_turtle"))
        return self._evidence

    @property
    def graph(self):
        return self.evidence.graph

    def _compute(self):
        if self._rows is not None:
            return
        evidence = self.evidence
        declared = typed_uris(evidence.graph, FOAF.Person)
        courses = typed_uris(evidence.graph, AIISO.Course)
        groups = typed_uris(evidence.graph, FOAF.Group)
        overlapping = (declared & (courses | groups)) | (courses & groups)
        stage_people = declared - overlapping
        issues = []
        participation = validated_participation(evidence.graph, stage_people, issues, overlapping)
        roster = {URIRef(person["id"]) for person in self.source.people}
        pair_facts = _pair_facts(evidence.graph, roster, stage_people, issues)
        self._rows = [
            _pair_weights(pair, relations, stage_people, participation, evidence, issues,
                          self.source.weight_profile)
            for pair, relations in sorted(pair_facts.items())
        ]
        self._issues = sorted(issues, key=lambda issue: (
            issue["predicate"], issue["subject"], issue["object"]))

    @property
    def weight_rows(self):
        self._compute()
        return self._rows

    @property
    def issues(self):
        self._compute()
        return self._issues


class InferenceStageSource:
    """Request-scoped access to one completed inference job's saved stages."""

    def __init__(self, store, dataset_id, job_id, weight_profile=None, job=None):
        self.store = store
        self.dataset_id = dataset_id
        self.job_id = job_id
        self.job = job if job is not None else inference_jobs.read_job(
            store, dataset_id, job_id)
        self.result = inference_jobs.read_result(
            store, dataset_id, job_id, job=self.job)
        self.weight_profile = weight_profile or weight_profiles.EXAMPLE
        self.stages = {
            name: self.result["stages"][name] for name in STAGES
            if name in self.result["stages"]
            and (name != "S2" or self.job["mode"] == "rdfs-with-custom-rules")
        }
        self._raw_input = None
        self._evidence_raw = None
        self._people = None
        self._coverage = None
        self._views = {}

    @property
    def available_stages(self):
        return list(self.stages)

    @property
    def raw_input_graph(self):
        if self._raw_input is None:
            raw = Graph()
            if self.result.get("raw_turtle"):
                raw.parse(data=self.result["raw_turtle"], format="turtle",
                          publicID=self.job.get("data_base_iri"))
            self._raw_input = raw
        return self._raw_input

    @property
    def _raw_for_evidence(self):
        if self._evidence_raw is None:
            incomplete = any(saved.get("triples") is None for saved in self.stages.values())
            self._evidence_raw = (self.raw_input_graph
                                  if self.result.get("raw_turtle") and incomplete else Graph())
        return self._evidence_raw

    @property
    def people(self):
        if self._people is None:
            self._people = list(job_people(self.stages, self._raw_for_evidence).values())
        return self._people

    @property
    def person_ids(self):
        return [person["id"] for person in self.people]

    @property
    def coverage(self):
        if self._coverage is None:
            metadata = read_snapshot_metadata(
                self.store, self.dataset_id, self.job["data_version"])
            self._coverage = recorded_coverage(metadata or {})
        return self._coverage

    def stage(self, name):
        if name not in self.stages:
            raise ValueError(f"此推論工作沒有可用的 {name} 階段。")
        if name not in self._views:
            self._views[name] = StageView(self, name)
        return self._views[name]
