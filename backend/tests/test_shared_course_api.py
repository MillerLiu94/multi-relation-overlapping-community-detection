"""Known answers for the shared-course rule and the published schema."""
import json
from pathlib import Path

from fastapi.testclient import TestClient
from rdflib import Graph, Literal, RDF
from rdflib.namespace import RDFS

from app.generation.vocabulary import AIISO, ENROLLED_IN, EX, FOAF, STUDENT, TEACHER, TEACHES_COURSE
from app.http import routes
from app.main import app


def fixture_graph():
    graph = Graph()
    a, b, teacher, solo = (EX[f"person/{name}"] for name in ("a", "b", "teacher", "solo"))
    c1, c2, c3 = (EX[f"course/{name}"] for name in ("c1", "c2", "c3"))
    for person in (a, b, teacher, solo):
        graph.add((person, RDF.type, FOAF.Person))
        graph.add((person, FOAF.name, Literal(str(person).rsplit('/', 1)[-1])))
    graph.add((a, RDF.type, STUDENT))
    graph.add((a, RDF.type, TEACHER))
    for course in (c1, c2, c3):
        graph.add((course, RDF.type, AIISO.Course))
        graph.add((course, FOAF.name, Literal(str(course).rsplit('/', 1)[-1])))
    for person, course in ((a, c1), (b, c1), (a, c2), (b, c2), (solo, c3)):
        graph.add((person, ENROLLED_IN, course))
    graph.add((teacher, TEACHES_COURSE, c1))
    return graph


def save_legacy(directory, graph):
    (directory / 'old.json').write_text(json.dumps({'id': 'old', 'generator_version': '1.1.1'}), encoding='utf-8')
    graph.serialize(destination=directory / 'old.ttl', format='turtle')


def test_shared_course_is_recomputed_from_legacy_dataset(monkeypatch, tmp_path):
    graph = fixture_graph()
    save_legacy(tmp_path, graph)
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    client = TestClient(app)
    response = client.get('/api/datasets/old/person-relationships')
    assert response.status_code == 200
    result = response.json()
    assert result['rule_version'] == 'shared-participation-v1'
    assert result['historical_version'] == 'unknown'
    assert result['generation_status'] == {'friends': 'not_generated', 'blood': 'not_generated'}
    assert len(result['relationships']) == 1
    relation = result['relationships'][0]
    assert [p['label'] for p in relation['people']] == ['a', 'b']
    assert relation['type']['label'] == '共同修課'
    assert relation['category']['label'] == '共同參與關係'
    assert [c['label'] for c in relation['evidence']] == ['c1', 'c2']
    assert client.get('/api/datasets/old/tables').status_code == 200
    assert client.get('/api/datasets/old/graph').status_code == 200

    # Removing one source fact must remove just that evidence; no result is persisted.
    graph.remove((EX['person/b'], ENROLLED_IN, EX['course/c2']))
    graph.serialize(destination=tmp_path / 'old.ttl', format='turtle')
    changed = client.get('/api/datasets/old/person-relationships').json()
    assert [c['label'] for c in changed['relationships'][0]['evidence']] == ['c1']
    graph.remove((EX['person/b'], ENROLLED_IN, EX['course/c1']))
    graph.serialize(destination=tmp_path / 'old.ttl', format='turtle')
    assert client.get('/api/datasets/old/person-relationships').json()['relationships'] == []
    assert client.get('/api/datasets/missing/person-relationships').status_code == 404
    (tmp_path / 'old.json').write_text(json.dumps({'id': 'old'}), encoding='utf-8')
    unknown = client.get('/api/datasets/old/person-relationships').json()
    assert unknown['generation_status'] == {'friends': 'unknown', 'blood': 'unknown'}


def test_large_dataset_returns_all_shared_course_relations_and_six_tables(monkeypatch, tmp_path):
    graph = Graph()
    course = EX['course/large']
    graph.add((course, RDF.type, AIISO.Course))
    graph.add((course, FOAF.name, Literal('Large Course')))
    for index in range(36):
        person = EX[f'person/large-{index:02d}']
        graph.add((person, RDF.type, FOAF.Person))
        graph.add((person, FOAF.name, Literal(f'Researcher {index:02d}')))
        graph.add((person, ENROLLED_IN, course))
    save_legacy(tmp_path, graph)
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    client = TestClient(app)

    response = client.get('/api/datasets/old/person-relationships')
    assert response.status_code == 200
    relationships = response.json()['relationships']
    assert len(relationships) == 630
    assert all(item['evidence'][0]['label'] == 'Large Course' for item in relationships)
    tables = client.get('/api/datasets/old/tables')
    assert tables.status_code == 200
    assert set(tables.json()) == {'people', 'courses', 'communities', 'enrollment', 'teaching', 'membership'}
    assert client.get('/api/datasets/old/graph').status_code == 200


def test_schema_is_readable_and_preserves_relation_semantics():
    response = TestClient(app).get('/api/schema')
    assert response.status_code == 200
    schema = Graph().parse(data=response.text, format='turtle')
    rel_friend = 'http://purl.org/vocab/relationship/friendOf'
    from rdflib import URIRef
    assert (STUDENT, RDFS.subClassOf, FOAF.Person) in schema
    assert (TEACHER, RDFS.subClassOf, FOAF.Person) in schema
    assert (ENROLLED_IN, RDFS.range, AIISO.Course) in schema
    assert (TEACHES_COURSE, RDFS.range, AIISO.Course) in schema
    assert (URIRef(rel_friend), RDFS.subPropertyOf, FOAF.knows) in schema
    assert (EX.biologicalSiblingOf, RDFS.subPropertyOf, EX.bloodRelatedTo) in schema
    assert (EX.biologicalParentOf, RDFS.subPropertyOf, EX.bloodRelatedTo) in schema
    assert (EX.sharedCourseWith, RDFS.subPropertyOf, EX.sharedParticipationWith) in schema
    assert (EX.sharedCommunityWith, RDFS.subPropertyOf, EX.sharedParticipationWith) in schema
