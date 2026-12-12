"""Executable reference checks for the independent Section 1 v0.5 fixture."""
import json
from itertools import combinations
from pathlib import Path

from app.validation.checks import validate
from owlrl import DeductiveClosure, RDFS_Semantics
from rdflib import Graph, RDF, RDFS, Namespace
from rdflib.namespace import FOAF

FIXTURE = Path(__file__).parent / "fixtures" / "rdfs-v05"
EX = Namespace("https://example.org/national-science/")
REL = Namespace("http://purl.org/vocab/relationship/")
CASE = Namespace("https://example.org/national-science/test/rdfs-v05/")
AIISO = Namespace("http://purl.org/vocab/aiiso/schema#")


def triples(path: str) -> set[tuple]:
    return set(Graph().parse(FIXTURE / path, format="turtle"))


def parsed_graph(path: str) -> Graph:
    return Graph().parse(FIXTURE / path, format="turtle")


def case_facts(facts: set[tuple]) -> set[tuple]:
    return {fact for fact in facts if str(fact[0]).startswith(str(CASE))}


def materialize_rdfs(source: set[tuple]) -> set[tuple]:
    """Return full RDFS closure, including axiomatic and datatype triples."""
    graph = Graph()
    for fact in source:
        graph.add(fact)
    DeductiveClosure(RDFS_Semantics, axiomatic_triples=True,
                     datatype_axioms=True).expand(graph)
    return set(graph)


def raw_role_findings(graph: Graph) -> list[dict[str, str]]:
    """Extract the T10 missing-role finding from the ordinary raw-data validator."""
    return [{
        "severity": issue["severity"], "code": issue["code"],
        "source": str(issue["source"]).removeprefix(str(CASE)),
        "predicate": "ex:enrolledIn",
        "target": str(issue["target"]).removeprefix(str(CASE)),
        "required_role": "ex:Student",
    } for issue in validate(graph)
        if issue["code"] == "relation_role" and issue["predicate"] == str(EX.enrolledIn)]


def shared_relationships(graph: set[tuple]) -> tuple[set[tuple], dict[str, list[str]]]:
    people = {subject for subject, predicate, kind in graph
              if predicate == RDF.type and kind == FOAF.Person}
    groups = {subject for subject, predicate, kind in graph
              if predicate == RDF.type and kind == FOAF.Group}
    edges, evidence = set(), {"R1": [], "R2": []}
    for first, second in combinations(sorted(people, key=str), 2):
        common_courses = {course for person, predicate, course in graph
                          if person == first and predicate == EX.enrolledIn} & {
            course for person, predicate, course in graph
            if person == second and predicate == EX.enrolledIn}
        if common_courses:
            evidence["R1"].extend(str(item) for item in common_courses)
            edges.update({(first, EX.sharedCourseWith, second),
                          (second, EX.sharedCourseWith, first)})
        common_groups = {group for group, predicate, person in graph
                         if predicate == FOAF.member and person == first and group in groups} & {
            group for group, predicate, person in graph
            if predicate == FOAF.member and person == second and group in groups}
        if common_groups:
            evidence["R2"].extend(str(item) for item in common_groups)
            edges.update({(first, EX.sharedCommunityWith, second),
                          (second, EX.sharedCommunityWith, first)})
    return edges, {key: sorted(set(values)) for key, values in evidence.items()}


def test_raw_fixture_and_acceptance_schema_are_independent_and_fixed():
    raw, schema = triples("raw.ttl"), triples("schema-v0.5.ttl")
    result = json.loads((FIXTURE / "expected-results.json").read_text(encoding="utf-8"))
    assert len(raw) == result["raw_data_check"]["triples"] == 8
    saved_raw_check = json.loads((FIXTURE / "raw-check-results.json").read_text(encoding="utf-8"))
    assert raw_role_findings(parsed_graph("raw.ttl")) == saved_raw_check["findings"]
    assert saved_raw_check["findings"][0]["source"] == "A"
    assert (CASE.B, RDF.type, EX.Student) in raw
    assert (CASE.Group1, RDF.type, FOAF.Group) in raw
    assert not any((entity, RDF.type, kind) in raw
                   for entity, kind in ((CASE.A, EX.Student), (CASE.T, EX.Teacher),
                                        (CASE.A, FOAF.Person), (CASE.B, FOAF.Person),
                                        (CASE.T, FOAF.Person), (CASE.Course1, AIISO.Course)))
    assert (EX.enrolledIn, RDFS.domain, EX.Student) in schema
    assert (EX.teachesCourse, RDFS.domain, EX.Teacher) in schema
    assert (EX.enrolledIn, RDFS.domain, FOAF.Person) not in schema
    assert (EX.teachesCourse, RDFS.domain, FOAF.Person) not in schema
    assert result["raw_data_check"]["result_file"] == "raw-check-results.json"


def test_standard_rdfs_delta_matches_saved_results_and_forbidden_facts():
    raw, schema = triples("raw.ttl"), triples("schema-v0.5.ttl")
    original = set(raw)
    closure = materialize_rdfs(raw | schema)
    delta = closure - raw - schema
    assert delta == triples("standard-rdfs-full-delta.ttl")
    required_facts = triples("standard-rdfs-delta.ttl")
    schema_hierarchy = {fact for fact in delta if fact[1] == RDFS.subPropertyOf
                        and fact[0] != fact[2] and str(fact[0]).startswith(str(EX))
                        and str(fact[2]).startswith(str(EX))}
    assert required_facts <= closure
    assert schema_hierarchy == triples("schema-rdfs-delta.ttl")
    result = json.loads((FIXTURE / "expected-results.json").read_text(encoding="utf-8"))
    assert len(closure) == result["standard_rdfs"]["closure_triples"] == 480
    assert len(delta) == result["standard_rdfs"]["new_triples"] == 450
    assert len(case_facts(delta)) == result["standard_rdfs"]["case_subject_triples"] == 14
    assert len(required_facts) == result["standard_rdfs"]["required_case_facts"] == 9
    assert {(CASE.A, RDF.type, EX.Student), (CASE.T, RDF.type, EX.Teacher),
            (CASE.A, RDF.type, FOAF.Person), (CASE.B, RDF.type, FOAF.Person),
            (CASE.T, RDF.type, FOAF.Person), (CASE.Course1, RDF.type, AIISO.Course),
            (CASE.A, EX.bloodRelatedTo, CASE.B),
            (CASE.A, EX.biologicalKinshipWith, CASE.B),
            (CASE.A, EX.personRelation, CASE.B)} <= closure
    assert not ({(CASE.A, EX.sharedCourseWith, CASE.B), (CASE.A, EX.sharedCommunityWith, CASE.B),
                 (CASE.A, REL.friendOf, CASE.B),
                 (CASE.B, EX.biologicalSiblingOf, CASE.A),
                 (CASE.A, FOAF.member, CASE.Group1)} & closure)
    assert raw == original


def test_custom_rules_evidence_and_second_rdfs_delta_are_saved():
    raw, schema = triples("raw.ttl"), triples("schema-v0.5.ttl")
    first = materialize_rdfs(raw | schema)
    custom, evidence = shared_relationships(first)
    expected = json.loads((FIXTURE / "expected-results.json").read_text(encoding="utf-8"))
    assert custom == case_facts(triples("custom-rules-delta.ttl"))
    assert len(custom) == expected["custom_rules"]["new_triples"] == 4
    assert evidence == {"R1": [str(CASE.Course1)], "R2": [str(CASE.Group1)]}
    records = {item["id"]: item for item in expected["custom_rules"]["relationships"]}
    assert records["R1"]["property"] == "ex:sharedCourseWith"
    assert records["R1"]["pair"] == ["A", "B"]
    assert records["R1"]["evidence"] == "Course1"
    assert records["R2"]["property"] == "ex:sharedCommunityWith"
    assert records["R2"]["pair"] == ["A", "B"]
    assert records["R2"]["evidence"] == "Group1"
    assert expected["custom_rules"]["excluded_people"] == ["T"]
    second = materialize_rdfs(first | custom)
    post_delta = case_facts(second - first - custom)
    assert post_delta == case_facts(triples("post-rules-rdfs-delta.ttl"))
    assert len(post_delta) == expected["post_rules_rdfs"]["new_triples"] == 3
    assert (CASE.A, EX.personRelation, CASE.B) not in post_delta
    assert (CASE.B, EX.personRelation, CASE.A) in post_delta
    cumulative = second - raw - schema
    assert len(cumulative) == expected["T07"]["cumulative_new_triples"] == 457
    assert len(second) == expected["T07"]["final_closure_triples"] == 487
    assert len(case_facts(cumulative)) == expected["T07"]["case_subject_triples"] == 21
    rerun = materialize_rdfs(materialize_rdfs(raw | schema) | shared_relationships(first)[0])
    assert second == rerun


def test_distance_and_fixed_context_projection_are_explicit():
    raw, schema = triples("raw.ttl"), triples("schema-v0.5.ttl")
    closure = materialize_rdfs(raw | schema)
    result = json.loads((FIXTURE / "expected-results.json").read_text(encoding="utf-8"))
    context = result["T09"]
    kinds = [EX.Student, EX.Teacher, FOAF.Person]
    people = [CASE.A, CASE.B, CASE.T]
    raw_types = [[int((person, RDF.type, kind) in raw) for kind in kinds]
                 for person in people]
    inferred_types = [[int((person, RDF.type, kind) in closure) for kind in kinds]
                      for person in people]
    assert raw_types == context["people_raw"]
    assert inferred_types == context["people_rdfs"]
    for stage in ((raw, "raw"), (closure, "rdfs")):
        graph, label = stage
        assert context["course_type"][label] == int(
            (CASE.Course1, RDF.type, AIISO.Course) in graph)
        assert context["community_type"][label] == int(
            (CASE.Group1, RDF.type, FOAF.Group) in graph)
        assert context["enrollment"][label] == [int((person, EX.enrolledIn, CASE.Course1) in graph)
                                                for person in people]
        assert context["teaching"][label] == [int((person, EX.teachesCourse, CASE.Course1) in graph)
                                              for person in people]
        assert context["membership"][label] == [
            int((CASE.Group1, FOAF.member, person) in graph) for person in people]
    assert result["T08"]["weight_sum"] == 8
    assert result["T08"]["unweighted_frequency_distance"] == 1 / 8
    assert context["membership"]["rdf_direction"].startswith("Group1 foaf:member")
    assert (CASE.A, FOAF.member, CASE.Group1) not in raw
