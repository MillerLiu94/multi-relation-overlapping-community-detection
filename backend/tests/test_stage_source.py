"""Focused tests for the request-scoped inference stage source."""
import pytest
from rdflib import URIRef

from app.http import routes
from app.ontology import inference_jobs
from app.relationship_analysis.stage_source import InferenceStageSource
from app.relationship_analysis.stage_weights import stage_weights
from app.validation.history import snapshot
from tests.test_stage_weights_api import ACCEPTANCE, ACCEPTANCE_IRI, prepare, submit


def _job_id(monkeypatch, tmp_path, mode="rdfs-with-custom-rules"):
    client, inputs = prepare(monkeypatch, tmp_path)
    (tmp_path / "study.ttl").write_bytes(ACCEPTANCE.read_bytes())
    inputs["data_version"], _, _ = snapshot(routes.store, "study")
    url = submit(client, inputs, mode)
    return url.rsplit("/", 1)[-1]


def test_source_reads_completed_job_once_and_reuses_views(monkeypatch, tmp_path):
    job_id = _job_id(monkeypatch, tmp_path)
    calls = []
    original_job = inference_jobs.read_job
    original_result = inference_jobs.read_result

    def read_job(*args, **kwargs):
        calls.append("job")
        return original_job(*args, **kwargs)

    def read_result(*args, **kwargs):
        calls.append("result")
        return original_result(*args, **kwargs)

    monkeypatch.setattr(inference_jobs, "read_job", read_job)
    monkeypatch.setattr(inference_jobs, "read_result", read_result)

    source = InferenceStageSource(routes.store, "study", job_id)
    first = source.stage("S0")
    second = source.stage("S1")

    assert calls == ["job", "result"]
    assert source.stage("S0") is first
    assert first.people is source.people is second.people
    assert [person["id"] for person in source.people] == [
        ACCEPTANCE_IRI + name for name in "ABT"]
    assert source.available_stages == ["S0", "S1", "S2"]
    assert first.weight_rows is source.stage("S0").weight_rows
    _ = first.issues, source.coverage
    assert calls == ["job", "result"]


def test_standard_job_omits_unavailable_s2(monkeypatch, tmp_path):
    job_id = _job_id(monkeypatch, tmp_path, "standard-rdfs")
    source = InferenceStageSource(routes.store, "study", job_id)

    assert source.available_stages == ["S0", "S1"]
    with pytest.raises(ValueError, match="此推論工作沒有可用的 S2 階段"):
        source.stage("S2")
    assert source.stage("S1").weight_rows


def test_stage_view_projects_cached_evidence_and_weight_rows(monkeypatch, tmp_path):
    job_id = _job_id(monkeypatch, tmp_path)
    source = InferenceStageSource(routes.store, "study", job_id)
    view = source.stage("S1")
    rows = view.weight_rows
    pair_people = [ACCEPTANCE_IRI + name for name in "AB"]
    pair = next(row for row in rows if row["people"] == pair_people)

    assert pair["total_weight"] == 5
    assert [kind for kind, relation in pair["relationships"].items()
            if relation["counted"]] == ["R4"]
    assert pair["relationships"]["R4"]["fact_status"] == "acquired"
    assert view.graph is view.evidence.graph
    assert URIRef(pair_people[0]) in set(view.graph.subjects())
    assert source.coverage["R4"] == "unknown"


def test_stage_weights_serializes_filtered_pair_without_private_key(monkeypatch, tmp_path):
    job_id = _job_id(monkeypatch, tmp_path)
    a, b = (ACCEPTANCE_IRI + name for name in "AB")

    result = stage_weights(routes.store, "study", job_id, "S1", [b, a])

    assert result["pairs"][0]["people"] == [a, b]
    assert result["pairs"][0]["total_weight"] == 5
    assert len(result["people"]) == 3
    assert "_all_pairs" not in result
    full = stage_weights(routes.store, "study", job_id, "S1")
    assert len(full["pairs"]) > 1
    with pytest.raises(ValueError, match="請指定此推論工作中的兩個不同人物 URI"):
        stage_weights(routes.store, "study", job_id, "S1", [a])
