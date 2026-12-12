import json
from pathlib import Path

from app.http import routes
from app.ontology import custom_inference
from app.validation.history import snapshot
from tests.test_inference_replay import wait_for_job
from tests.test_standard_inference_api import EX, prepare

ACCEPTANCE = Path(__file__).resolve().parent / "fixtures" / "rdfs-v05" / "standard-acceptance.ttl"
ACCEPTANCE_IRI = EX + "test/rdfs-v05/"
JOBS = "/api/datasets/study/inference-jobs"


def submit(client, inputs, mode="rdfs-with-custom-rules"):
    response = client.post(JOBS, json={**inputs, "mode": mode})
    assert response.status_code == 202, response.text
    url = f'{JOBS}/{response.json()["id"]}'
    assert wait_for_job(client, url)["status"] == "completed"
    return url


def weights(client, job_url, stage, *pair):
    response = client.get(f"{job_url}/stage-weights/{stage}", params={"person": pair})
    assert response.status_code == 200, response.text
    return response.json()


def test_first_round_case_uses_saved_stage_facts_and_evidence(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    (tmp_path / "study.ttl").write_bytes(ACCEPTANCE.read_bytes())
    inputs["data_version"], _, _ = snapshot(routes.store, "study")
    url = submit(client, inputs)
    standard = submit(client, inputs, "standard-rdfs")
    (tmp_path / "study.ttl").write_text("# newer raw data", encoding="utf-8")
    (tmp_path / "study.json").write_text('{"generation_status":{"blood":"generated"}}', encoding="utf-8")

    a, b, t = (ACCEPTANCE_IRI + name for name in "ABT")
    for stage, total, counted in [("S0", 0, []), ("S1", 5, ["R4"]), ("S2", 8, ["R1", "R2", "R4"])]:
        result = weights(client, url, stage, b, a)
        assert [person["id"] for person in result["people"]] == [a, b, t]
        assert result["data_version"] == inputs["data_version"]
        assert result["schema_id"] == inputs["schema_id"]
        assert result["schema_version"] == inputs["schema_version"]
        assert result["rule_version"] == custom_inference.LATEST_RULE_VERSION
        assert result["weight_profile"]["weights"] == {"R1": 1, "R2": 2, "R3": 3, "R4": 5}
        assert result["coverage"]["R4"] == "unknown"
        assert not result["coverage_complete"]
        pair, = result["pairs"]
        assert pair["people"] == [a, b]
        assert pair["total_weight"] == total
        assert list(pair["relationships"]) == ["R1", "R2", "R3", "R4"]
        assert [kind for kind, row in pair["relationships"].items() if row["counted"]] == counted
        assert pair["relationships"]["R3"]["fact_status"] == "not_acquired"
        if stage != "S0":
            blood = pair["relationships"]["R4"]
            assert blood["facts"] == [{
                "triple": [f"<{a}>", f"<{EX}bloodRelatedTo>", f"<{b}>"],
                "source": "standard-rdfs",
            }]
            assert {"triple": [f"<{a}>", f"<{EX}biologicalSiblingOf>", f"<{b}>"],
                    "source": "raw"} in blood["supporting_facts"]
        if stage == "S2":
            course, group = ACCEPTANCE_IRI + "Course1", ACCEPTANCE_IRI + "Group1"
            for kind, predicate, item, support in [
                ("R1", "sharedCourseWith", course, [a, EX + "enrolledIn", course]),
                ("R2", "sharedCommunityWith", group, [group, "http://xmlns.com/foaf/0.1/member", a]),
            ]:
                row = pair["relationships"][kind]
                assert len(row["facts"]) == 2
                assert {fact["source"] for fact in row["facts"]} == {"custom-rules"}
                assert {fact["triple"][1] for fact in row["facts"]} == {f"<{EX}{predicate}>"}
                assert row["shared_entities"][0]["id"] == item
                assert {"triple": [f"<{term}>" for term in support],
                        "source": "raw"} in row["supporting_facts"]

    assert client.get(f"{standard}/stage-weights/S2").status_code == 409
    assert weights(client, standard, "S1", a, b)["pairs"][0]["total_weight"] == 5
    assert set(client.get(f"{url}/result").json()["comparison"]["stages"]) == {"S0", "S1", "S2"}


def test_stage_reports_bad_facts_alongside_valid_relationships(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    (tmp_path / "study.json").write_text(json.dumps({
        "id": "study", "generator_version": "1.3.1",
        "generation_status": {"blood": "generated"},
    }), encoding="utf-8")
    (tmp_path / "study.ttl").write_text(f"""
        @prefix ex: <{EX}> .
        @prefix foaf: <http://xmlns.com/foaf/0.1/> .
        @prefix rel: <http://purl.org/vocab/relationship/> .
        @prefix aiiso: <http://purl.org/vocab/aiiso/schema#> .
        ex:A a foaf:Person ; ex:sharedCourseWith ex:B ; ex:sharedCommunityWith ex:B ;
            rel:friendOf ex:B, ex:A, "invalid" ; ex:bloodRelatedTo ex:B .
        ex:B a foaf:Person ; rel:friendOf ex:A ; ex:biologicalParentOf ex:A .
        ex:Course a aiiso:Course ; rel:friendOf ex:A .
        ex:Isolated a foaf:Person .
    """, encoding="utf-8")
    inputs["data_version"], _, _ = snapshot(routes.store, "study")
    url = submit(client, inputs, "standard-rdfs")
    result = weights(client, url, "S0")

    assert result["coverage"] == {
        "R1": "complete", "R2": "complete", "R3": "not_generated", "R4": "complete",
    }
    assert {issue["code"] for issue in result["issues"]} == {
        "missing_evidence", "invalid_endpoint", "self_relation",
    }
    pair = next(row for row in result["pairs"] if row["people"] == [EX + "A", EX + "B"])
    assert pair["total_weight"] == 8
    assert pair["relationships"]["R1"]["fact_status"] == "acquired"
    assert pair["relationships"]["R1"]["weight"] == 0
    assert pair["relationships"]["R2"]["fact_status"] == "acquired"
    assert pair["relationships"]["R2"]["weight"] == 0
    assert pair["relationships"]["R3"]["weight"] == 3
    assert len(pair["relationships"]["R3"]["facts"]) == 2
    assert pair["relationships"]["R4"]["supporting_facts"] == [{
        "triple": [f"<{EX}B>", f"<{EX}biologicalParentOf>", f"<{EX}A>"], "source": "raw",
    }]
    assert weights(client, url, "S0", EX + "Isolated", EX + "A")["pairs"][0]["total_weight"] == 0
    inferred = weights(client, url, "S1", EX + "Course", EX + "A")
    assert inferred["pairs"][0]["total_weight"] == 0
    assert any(issue["subject"] == EX + "Course" and issue["code"] == "invalid_endpoint"
               for issue in inferred["issues"])


def test_saved_source_stage_is_displayed_when_detailed_acquisition_is_missing(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    raw = tmp_path / "study.ttl"
    raw.write_bytes(raw.read_bytes() + b"ex:Isolated a foaf:Person .")
    inputs["data_version"], _, _ = snapshot(routes.store, "study")
    url = submit(client, inputs)
    job = client.get(url).json()
    path = tmp_path / job["result_location"]
    initial = json.loads(path.read_text(encoding="utf-8"))
    for archive in initial["stages"].values():
        del archive["triples"]
        archive["facts"] = [{"triple": row["triple"]} for row in archive["facts"]
                            if row["triple"][0] != f"<{EX}Isolated>"]
    path.write_text(json.dumps(initial), encoding="utf-8")

    result = weights(client, url, "S2", EX + "B", EX + "T")
    blood = result["pairs"][0]["relationships"]["R4"]
    assert blood["facts"] == [{
        "source": "S1",
        "triple": [f"<{EX}T>", f"<{EX}bloodRelatedTo>", f"<{EX}B>"],
    }]
    assert blood["supporting_facts"] == [{
        "source": "raw",
        "triple": [f"<{EX}T>", f"<{EX}biologicalParentOf>", f"<{EX}B>"],
    }]
    assert EX + "Isolated" in {person["id"] for person in result["people"]}


def test_post_rules_rdfs_fact_preserves_acquisition_source(monkeypatch, tmp_path):
    client, inputs = prepare(monkeypatch, tmp_path)
    raw = tmp_path / "study.ttl"
    raw.write_bytes(raw.read_bytes() + b"""
        @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
        ex:sharedCourseWith rdfs:subPropertyOf rel:friendOf .
        ex:acquainted rdfs:subPropertyOf rel:friendOf .
        ex:A ex:acquainted ex:B .
    """)
    inputs["data_version"], _, _ = snapshot(routes.store, "study")
    url = submit(client, inputs)

    r3 = weights(client, url, "S2", EX + "A", EX + "B")["pairs"][0]["relationships"]["R3"]
    assert r3["weight"] == 3
    assert {fact["source"] for fact in r3["facts"]} == {"standard-rdfs", "post-rules-rdfs"}
    assert r3["supporting_facts"] == [
        {"triple": [f"<{EX}A>", f"<{EX}acquainted>", f"<{EX}B>"], "source": "raw"},
        {"triple": [f"<{EX}B>", f"<{EX}sharedCourseWith>", f"<{EX}A>"], "source": "custom-rules"},
    ]
