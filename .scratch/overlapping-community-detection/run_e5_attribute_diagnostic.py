"""Re-run the formal E5 and person-attribute diagnostic cases."""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ISSUE = ROOT / ".scratch" / "overlapping-community-detection"
FORMAL = ISSUE / "formal-runs"
ARTIFACTS = FORMAL / "attribute-diagnostic"
INPUTS = ARTIFACTS / "inputs"
THRESHOLDS = [0.2, 0.4, 0.5, 1.0]
SELECTED_TYPES = ["R1", "R2", "R3", "R4"]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "backend"), str(ISSUE)]

from fastapi.testclient import TestClient
from rdflib import Graph, RDF, URIRef
from rdflib.namespace import FOAF

from app.datasets.store import DatasetStore
from app.http import routes
from app.lattices.service import create as create_lattices
from app.main import app
import e5_attribute_diagnostic_report as report

MUSIC = URIRef("https://example.org/national-science/value/音樂")


def _prepare_inputs():
    INPUTS.mkdir(parents=True, exist_ok=True)
    baseline = INPUTS / "assortative-base.ttl"
    interest = INPUTS / "assortative-with-music.ttl"
    events_path = INPUTS / "assortative-events.json"
    if not baseline.exists():
        shutil.copyfile(FORMAL / "inputs" / "medium.ttl", baseline)
    if not events_path.exists():
        shutil.copyfile(FORMAL / "inputs" / "medium-assortative-events.json", events_path)
    base_graph = Graph().parse(baseline, format="turtle")
    people = sorted(base_graph.subjects(RDF.type, FOAF.Person), key=str)
    if len(people) != 18:
        raise AssertionError(f"expected 18 people, got {len(people)}")
    selected = people[::3]
    if len(selected) != 6:
        raise AssertionError(f"expected six interest members, got {len(selected)}")
    if not interest.exists():
        changed = Graph()
        for triple in base_graph:
            changed.add(triple)
        for person in selected:
            changed.add((person, FOAF.topic_interest, MUSIC))
        interest.write_text(changed.serialize(format="turtle").rstrip() + "\n",
                            encoding="utf-8", newline="\n")
    interest_graph = Graph().parse(interest, format="turtle")
    added = set(interest_graph) - set(base_graph)
    removed = set(base_graph) - set(interest_graph)
    expected_added = {(person, FOAF.topic_interest, MUSIC) for person in selected}
    if removed or added != expected_added:
        raise AssertionError("with-music input must add only the six common-interest triples")
    source_metadata = report.read(FORMAL / "inputs" / "medium.json")
    for identifier in ("e5diagnosticbase", "e5diagnosticmusic"):
        report.write(INPUTS / f"{identifier}.json", {**source_metadata, "id": identifier})
    return baseline, interest, events_path, sorted(map(str, selected))


def _request(client, path, payload=None):
    response = client.post(path, json=payload or {})
    if response.status_code != 201:
        raise RuntimeError(f"{path}: {response.status_code} {response.text}")
    return response.json()


def _run_case(store, client, identifier, turtle, metadata, events, weight_version):
    shutil.copyfile(turtle, store.directory / f"{identifier}.ttl")
    report.write(store.directory / f"{identifier}.json", {**metadata, "id": identifier})
    validation = _request(client, f"/api/datasets/{identifier}/validations")
    if not validation["passed"]:
        raise AssertionError(f"{identifier} input validation failed: {validation['issues']}")
    create_lattices(store, identifier)
    payload = {
        "mode": "E5", "selected_types": SELECTED_TYPES,
        "thresholds": THRESHOLDS, "minimum_size": 3,
        "weight_version": weight_version, "events": events["events"],
        **events["observation_period"], "observation_coverage": events["coverage"],
    }
    endpoint = f"/api/datasets/{identifier}/relationship-analysis/experiments"
    record = _request(client, endpoint, payload)
    replay = _request(client, f"{endpoint}/{record['id']}/replay")
    checks = {
        "config": replay["config"] == record["config"],
        "results": replay["results"] == record["results"],
        "rca_candidates": replay["rca"]["candidates"] == record["rca"]["candidates"],
        "initial_concepts": replay["rca"]["initial_concepts"] == record["rca"]["initial_concepts"],
        "e4_results": replay["e4_results"] == record["e4_results"],
    }
    if not all(checks.values()):
        raise AssertionError(f"{identifier} replay mismatch: {checks}")
    return record, {"run_id": record["id"], "checks": checks, "passed": True}


def main():
    formal = report.formal_e5()
    baseline_path, music_path, events_path, selected = _prepare_inputs()
    weight_version = formal[2]["weight_version"]
    if any(row["weight_version"] != weight_version for row in formal):
        raise AssertionError("formal E5 weight versions differ")
    events = report.read(events_path)
    metadata = report.read(INPUTS / "e5diagnosticbase.json")
    original_store = routes.store
    with tempfile.TemporaryDirectory(prefix="e5-attribute-diagnostic-") as temporary:
        store = DatasetStore(Path(temporary))
        routes.store = store
        try:
            with TestClient(app) as client:
                base, base_replay = _run_case(
                    store, client, "e5diagnosticbase", baseline_path, metadata,
                    events, weight_version)
                music, music_replay = _run_case(
                    store, client, "e5diagnosticmusic", music_path, metadata,
                    events, weight_version)
        finally:
            routes.store = original_store
    if base["rca"]["binary_relations"]["people"] != music["rca"]["binary_relations"]["people"]:
        raise AssertionError("person URI sets differ")
    if base["rca"]["binary_relations"]["pairs"] != music["rca"]["binary_relations"]["pairs"]:
        raise AssertionError("R1-R4 relationship pairs differ")
    matrices_equal = [row["distance_matrix"] for row in base["e4_results"]] == [
        row["distance_matrix"] for row in music["e4_results"]]
    if not matrices_equal or report.settings(base) != report.settings(music):
        raise AssertionError("distance matrices or clustering settings differ")
    if base["rca"]["candidates"]:
        raise AssertionError("original 18-person context must have no candidates")
    expected = tuple(selected)
    candidates = [row for row in music["rca"]["candidates"]
                 if tuple(sorted(row["people"])) == expected]
    if len(candidates) != 1 or len(music["rca"]["candidates"]) != 1:
        raise AssertionError("shared-interest six-person set did not become one candidate")
    comparison = report.candidate_comparison(music)[0]
    if not comparison["present_in_initial_concept"] or not comparison["relation_attributes"]:
        raise AssertionError("candidate is absent from initial concepts or has no relation attributes")
    if not all(row["covers_all_people"] for row in comparison["relation_attributes"]):
        raise AssertionError("a candidate relation attribute does not cover all people")
    report.write(ARTIFACTS / "baseline-e5-result.json", base)
    report.write(ARTIFACTS / "with-music-e5-result.json", music)
    report.write(ARTIFACTS / "baseline-replay.json", base_replay)
    report.write(ARTIFACTS / "with-music-replay.json", music_replay)
    baseline = report.case_summary(base, "baseline-e5-result.json", base_replay)
    with_music = report.case_summary(music, "with-music-e5-result.json", music_replay)
    invariants = {
        "person_uris_equal": True, "relationship_pairs_equal": True,
        "e4_distance_matrices_equal": matrices_equal,
        "clustering_settings_equal": True, "both_replays_passed": True,
        "base_turtle_sha256": hashlib.sha256(baseline_path.read_bytes()).hexdigest(),
        "with_music_turtle_sha256": hashlib.sha256(music_path.read_bytes()).hexdigest(),
        "events_sha256": hashlib.sha256(events_path.read_bytes()).hexdigest(),
    }
    report.write(ARTIFACTS / "comparison.json", {
        "formal_e5_empty_results": formal,
        "independent_comparison": {"baseline": baseline, "with_music": with_music},
        "invariants": invariants, "added_interest_people": selected,
    })
    (ARTIFACTS / "README.md").write_text(
        report.markdown(formal, baseline, with_music, invariants, selected),
        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
