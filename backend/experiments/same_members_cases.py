"""成員集合相同但固定點新增來源別名的三類別固定輸入案例。"""
import json

from app.generation.vocabulary import FOAF
from three_context_case_specs import SAME_MEMBERS_CASE
from three_context_cases import (
    COMMUNITY_NAMES, COURSE_NAMES, ENROLLMENT_PAIRS, PEOPLE_NAMES,
    _forward_record, build_graph, build_handoff, community, person,
)

IDENTIFIER = SAME_MEMBERS_CASE
MEMBERSHIP_PAIRS = (
    ("P", "X"), ("Q", "X"), ("R", "X"), ("R", "Y"),
    ("S", "Z"), ("T", "Z"),
)


def build_same_members_graph():
    graph = build_graph()
    graph.add((community("X"), FOAF.member, person("R")))
    return graph


def write_same_members_inputs(inputs_dir, identifier=IDENTIFIER):
    inputs_dir.mkdir(parents=True, exist_ok=True)
    turtle = inputs_dir / f"{identifier}.ttl"
    metadata = inputs_dir / f"{identifier}.json"
    turtle.write_text(
        build_same_members_graph().serialize(format="turtle").rstrip() + "\n",
        encoding="utf-8", newline="\n")
    metadata.write_text(json.dumps({
        "id": identifier, "generator_version": "1.6.0",
        "generation_status": {
            "friends": "not_generated", "blood": "not_generated"},
        "synthetic_case": {
            "people": list(PEOPLE_NAMES), "courses": list(COURSE_NAMES),
            "communities": list(COMMUNITY_NAMES),
            "enrollment": [list(pair) for pair in ENROLLMENT_PAIRS],
            "membership": [list(pair) for pair in MEMBERSHIP_PAIRS],
        },
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return turtle, metadata


def build_same_members_handoff(objects):
    handoff = build_handoff(objects, "sparse")
    pairs = [
        [str(person(a)), str(community(b))] for a, b in MEMBERSHIP_PAIRS]
    record = _forward_record("membership", objects, pairs, "sparse")
    handoff["dataset_id"] = IDENTIFIER
    handoff["relations"]["membership"]["version"] = record["version"]
    handoff["relations"]["membership"]["forward"] = record
    return handoff
