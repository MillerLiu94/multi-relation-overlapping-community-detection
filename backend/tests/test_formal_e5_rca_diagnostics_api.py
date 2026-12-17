"""HTTP contracts for one-round RCA attributes, concepts, and candidate scope."""
import json

from app.http import routes
from tests.formal_e5_helpers import (
    EXPERIMENTS, create_e5, e5_payload, five_graph, people, setup_study,
)

RELATION_KINDS = ("R1", "R2", "R3", "R4")


def _uris(names):
    return sorted(str(people()[name]) for name in names)


def _extent(names):
    return tuple(_uris(names))


def _pair(first, second):
    return str(people()[first]), str(people()[second])


def _formal_rca(monkeypatch, tmp_path, graph=None):
    client, version = setup_study(
        monkeypatch, tmp_path, graph if graph is not None else five_graph())
    record = create_e5(client, e5_payload(version))
    return record["rca"]


def test_relation_attributes_cover_initial_concepts_and_support_each_person(
        monkeypatch, tmp_path):
    rca = _formal_rca(monkeypatch, tmp_path)
    pairs = rca["binary_relations"]["pairs"]
    assert pairs["R1"] == [] and pairs["R2"] == []
    assert {frozenset(pair) for pair in pairs["R3"]} == {
        frozenset(_pair("P", "Q")), frozenset(_pair("Q", "R")), frozenset(_pair("R", "S"))}
    assert {frozenset(pair) for pair in pairs["R4"]} == {frozenset(_pair("P", "T"))}
    initial = rca["initial_concepts"]
    named = {_extent_from_concept(row) for row in initial if row["objects"]}
    assert named == {_extent("PQRST"), _extent("PQR")}
    attributes = rca["relation_attributes"]
    assert len({row["id"] for row in attributes}) == len(attributes)
    assert {(row["initial_concept_id"], row["type"]) for row in attributes} == {
        (concept["id"], kind) for concept in initial for kind in RELATION_KINDS}
    extents = {concept["id"]: _extent_from_concept(concept) for concept in initial}
    by_key = {(extents[row["initial_concept_id"]], row["type"]): row
              for row in attributes}
    assert len({key for key in by_key if key[0] in named}) == 8
    for concept_extent in (_extent("PQRST"), _extent("PQR")):
        assert by_key[concept_extent, "R1"]["objects"] == []
        assert by_key[concept_extent, "R2"]["objects"] == []
        assert by_key[concept_extent, "R3"]["objects"] == _uris("PQRS")
    assert by_key[_extent("PQRST"), "R4"]["objects"] == _uris("PT")
    assert by_key[_extent("PQR"), "R4"]["objects"] == _uris("T")
    for row in attributes:
        assert row["scaling_rule"] == rca["scaling_rule"] == "one_round_existential"
        supports = row["supporting_pairs_by_person"]
        assert sorted(supports) == row["objects"]
        flat = {tuple(pair) for pairs in supports.values() for pair in pairs}
        assert flat == {tuple(pair) for pair in row["supporting_pairs"]}
    for concept_extent in (_extent("PQRST"), _extent("PQR")):
        r3 = by_key[concept_extent, "R3"]["supporting_pairs_by_person"]
        assert {tuple(pair) for pair in r3[str(people()["Q"])]} == {
            (str(people()["Q"]), str(people()["P"])),
            (str(people()["Q"]), str(people()["R"])),
        }
        assert {tuple(pair) for pair in r3[str(people()["S"])]} == {
            (str(people()["S"]), str(people()["R"])),
        }


def test_recomputed_concepts_expose_extent_intent_and_diagnostics(monkeypatch, tmp_path):
    rca = _formal_rca(monkeypatch, tmp_path)
    assert {tuple(sorted(row["objects"])) for row in rca["scaled_concepts"]} == {
        _extent("PQRST"), _extent("PQRS"), _extent("PQR"),
        _extent("PT"), _extent("P"), _extent("T"), _extent(""),
    }
    concepts = {row["id"]: row for row in rca["scaled_concepts"]}
    diagnostics = rca["candidates"] + rca["excluded_concepts"]
    assert len(diagnostics) == len(concepts)
    assert {row["concept_id"] for row in diagnostics} == set(concepts)
    for row in diagnostics:
        concept = concepts[row["concept_id"]]
        assert row["extent"] == sorted(concept["objects"])
        assert row["intent"] == concept["attributes"]
        assert row["eligible"] is (row["exclusion_reason"] is None)
        assert (row["exclusion_reasons"] == []) is row["eligible"]
    by_extent = {tuple(row["extent"]): row for row in diagnostics}
    pt = by_extent[_extent("PT")]
    assert pt["eligible"] is False
    assert pt["exclusion_reason"] == "below_minimum_size"
    assert "below_minimum_size" in pt["exclusion_reasons"]
    full = by_extent[_extent("PQRST")]
    assert full["eligible"] is False
    assert full["exclusion_reason"] == "covers_all_people"
    assert full["intent"] == []


def test_candidate_scope_diagnostics_keep_narrowed_and_equal_candidates(monkeypatch, tmp_path):
    rca = _formal_rca(monkeypatch, tmp_path)
    candidates = {tuple(row["extent"]): row for row in rca["candidates"]}
    assert set(candidates) == {_extent("PQR"), _extent("PQRS")}
    pqr = candidates[_extent("PQR")]
    assert pqr["relation_attributes_narrowed"] is False
    assert pqr["original_attribute_people"] == pqr["full_intent_people"] == list(_extent("PQR"))
    pqrs = candidates[_extent("PQRS")]
    assert pqrs["relation_attributes_narrowed"] is True
    assert pqrs["original_attribute_people"] == list(_extent("PQRST"))
    assert pqrs["full_intent_people"] == list(_extent("PQRS"))
    assert all(row["eligible"] for row in candidates.values())
    assert all(row["relation_attributes"] for row in candidates.values())


def test_concept_without_relation_attributes_is_excluded_with_reason(monkeypatch, tmp_path):
    rca = _formal_rca(monkeypatch, tmp_path, graph=five_graph(relations=False))
    assert rca["status"] == "complete"
    assert len(rca["relation_attributes"]) == len(rca["initial_concepts"]) * 4
    assert all(row["objects"] == [] for row in rca["relation_attributes"])
    assert all(row["supporting_pairs_by_person"] == {} for row in rca["relation_attributes"])
    diagnostics = rca["candidates"] + rca["excluded_concepts"]
    assert {row["concept_id"] for row in diagnostics} == {
        row["id"] for row in rca["scaled_concepts"]}
    pqr = next(row for row in diagnostics if tuple(row["extent"]) == _extent("PQR"))
    assert pqr["eligible"] is False
    assert pqr["exclusion_reason"] == "no_relation_attributes"
    assert "no_relation_attributes" in pqr["exclusion_reasons"]


def test_replay_accepts_saved_relation_attributes_without_new_fields(
        monkeypatch, tmp_path):
    client, version = setup_study(monkeypatch, tmp_path, five_graph())
    record = create_e5(client, e5_payload(version))
    path = routes.store.directory / "community-experiments" / "study" / f"{record['id']}.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    legacy = ("id", "initial_concept_id", "type", "objects", "supporting_pairs")
    for section in (saved["input_basis"], saved["rca"]):
        section["relation_attributes"] = [
            {field: row[field] for field in legacy}
            for row in section["relation_attributes"]
        ]
    path.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
    response = client.post(f"{EXPERIMENTS}/{record['id']}/replay")
    assert response.status_code == 201, response.text
    replay = response.json()
    assert replay["rca"]["candidates"] == record["rca"]["candidates"]
    assert replay["rca"]["excluded_concepts"] == record["rca"]["excluded_concepts"]
    assert replay["rca"]["relation_attributes"][0]["scaling_rule"] == "one_round_existential"


def _extent_from_concept(concept):
    return tuple(sorted(concept["objects"]))
