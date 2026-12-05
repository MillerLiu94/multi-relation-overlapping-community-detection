import pytest

from app.ontology import custom_inference, standard_rdfs

EX = "https://example.org/national-science/"
FOAF = "http://xmlns.com/foaf/0.1/"
RAW = f"""@prefix ex: <{EX}> .
@prefix foaf: <{FOAF}> .
ex:alice ex:enrolledIn ex:course1, ex:course2 ; ex:sharedParticipationWith ex:bob .
ex:bob ex:enrolledIn ex:course1, ex:course2 .
ex:teacher ex:teachesCourse ex:course1 .
ex:club1 a foaf:Group ; foaf:member ex:alice, ex:bob, ex:untyped .
ex:club2 a foaf:Group ; foaf:member ex:alice, ex:bob .
ex:notAGroup foaf:member ex:alice, ex:teacher .
"""


def run_custom():
    schema = next(standard_rdfs.schemas())[1]
    return custom_inference.infer(RAW.encode(), schema, "https://example.org/data/")


def test_custom_stages_preserve_sources_and_aggregate_evidence():
    result = run_custom()
    repeated = run_custom()
    assert result["stages"] == repeated["stages"]
    assert result["rule_relationships"] == repeated["rule_relationships"]
    stages = result["stages"]
    rules = result["rule_relationships"]
    assert set(stages) == {"S0", "S1", "S2"}
    assert not {row["triple"][1] for row in stages["S1"]["facts"]} & {
        f"<{EX}sharedCourseWith>", f"<{EX}sharedCommunityWith>"}

    course, club = rules
    assert (course["rule"], course["property"], [item["id"] for item in course["evidence"]]) == (
        "R1", EX + "sharedCourseWith", [EX + "course1", EX + "course2"])
    assert (club["rule"], club["property"], [item["id"] for item in club["evidence"]]) == (
        "R2", EX + "sharedCommunityWith", [EX + "club1", EX + "club2"])
    assert [person["id"] for person in course["people"]] == [EX + "alice", EX + "bob"]
    assert len(rules) == 2
    assert all(row["people"][0]["id"] != row["people"][1]["id"] for row in rules)
    assert all(EX + "teacher" not in [person["id"] for person in row["people"]]
               for row in rules)

    sources = {tuple(row["triple"]): row["source"] for row in stages["S2"]["triples"]}
    for predicate in ("sharedCourseWith", "sharedCommunityWith"):
        assert sources[(f"<{EX}alice>", f"<{EX}{predicate}>", f"<{EX}bob>")] == "custom-rules"
        assert sources[(f"<{EX}bob>", f"<{EX}{predicate}>", f"<{EX}alice>")] == "custom-rules"
    assert sources[(f"<{EX}alice>", f"<{EX}personRelation>", f"<{EX}bob>")] == "standard-rdfs"
    assert sources[(f"<{EX}bob>", f"<{EX}personRelation>", f"<{EX}alice>")] == "post-rules-rdfs"
    assert result["statistics"]["S2"]["custom_rule_triples"] == 4
    assert result["statistics"]["S2"]["relationship_counts"] == {"R1": 1, "R2": 1}

    forbidden = {f"<{EX}socialRelationshipWith>", "<http://xmlns.com/foaf/0.1/knows>",
                 f"<{EX}bloodRelatedTo>"}
    assert not {row["triple"][1] for row in stages["S2"]["facts"]} & forbidden


def test_custom_course_rule_rejects_literals_and_preserves_resources():
    raw = f'''@prefix ex: <{EX}> .
        ex:alice ex:enrolledIn _:course, "not a course" .
        ex:bob ex:enrolledIn _:course .
        ex:carol ex:enrolledIn "not a course" .'''.encode()
    schema = next(standard_rdfs.schemas())[1]
    base = "https://example.org/data/"

    current = custom_inference.infer(raw, schema, base)
    course, = current["rule_relationships"]
    assert [person["id"] for person in course["people"]] == [EX + "alice", EX + "bob"]
    assert len(course["evidence"]) == 1
    assert course["evidence"][0]["id"] != "not a course"

    historical = custom_inference.infer(raw, schema, base, rule_version="shared-participation-v1")
    assert any(item["id"] == "not a course" for row in historical["rule_relationships"]
               for item in row["evidence"])


@pytest.mark.parametrize("infer", [standard_rdfs.infer, custom_inference.infer])
def test_r4_uses_the_blood_predicate_in_each_stage(infer):
    raw = f'''@prefix ex: <{EX}> .
        ex:A ex:bloodRelatedTo ex:B .
        ex:C ex:biologicalSiblingOf ex:D .
        ex:E ex:biologicalKinshipWith ex:F .'''.encode()
    schema = next(standard_rdfs.schemas())[1]
    result = infer(raw, schema, "https://example.org/data/")
    stages = result["comparison"]["stages"]
    s0 = stages["S0"]["tables"]["person_pairs"]
    s1 = stages["S1"]["tables"]["person_pairs"]
    assert s0["relation_labels"]["R4"] == EX + "bloodRelatedTo"
    assert [row[3] for row in s0["values"]] == [1, 0, 0]
    assert [row[3] for row in s1["values"]] == [1, 1, 0]
    evidence, = s0["row_entities"][1]["kinship_evidence"]
    assert (evidence["subject"]["uri"], evidence["object"]["uri"]) == (EX + "C", EX + "D")
