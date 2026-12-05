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
