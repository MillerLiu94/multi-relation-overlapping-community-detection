"""Friend generation and viewing through the dataset API."""
import json
from collections import Counter

import pytest
from fastapi.testclient import TestClient
from rdflib import Graph, Literal, RDF, URIRef
from rdflib.namespace import FOAF

from app.generation.vocabulary import AIISO, ENROLLED_IN, EX, STUDENT, TEACHER
from app.http import routes
from app.main import app

FRIEND = URIRef('http://purl.org/vocab/relationship/friendOf')


@pytest.fixture
def client_and_store(monkeypatch, tmp_path):
    store = routes.DatasetStore(tmp_path)
    monkeypatch.setattr(routes, 'store', store)
    return TestClient(app), store


def create(client, friends=None, **overrides):
    payload = {'students': 3, 'teachers': 2, 'overlapping_people': 1,
               'courses': 0, 'communities': 0, 'seed': 42, **overrides}
    if friends is not None:
        payload['friends'] = {'minimum': friends[0], 'maximum': friends[1]}
    return client.post('/api/datasets', json=payload)


def pairs(graph):
    edges = list(graph.subject_objects(FRIEND))
    normalized = {tuple(sorted((str(a), str(b)))) for a, b in edges}
    assert all(a != b for a, b in edges)
    assert len(normalized) == len(edges)
    return normalized


def test_default_generation_survives_save_reload_and_reproduces(client_and_store):
    client, store = client_and_store
    first = create(client)
    assert first.status_code == 201, first.text
    metadata = first.json()
    assert metadata['config']['friends'] == {'minimum': 0, 'maximum': 3}
    assert metadata['config']['seed'] == 42
    assert metadata['generator_version']
    first_graph, persisted = store.load(metadata['id'])
    assert persisted == metadata
    people = set(first_graph.subjects(RDF.type, FOAF.Person))
    degrees = Counter(person for pair in pairs(first_graph) for person in pair)
    assert len(people) == 4
    assert all(0 <= degrees[str(person)] <= 3 for person in people)
    second = create(client)
    assert second.status_code == 201, second.text
    second_graph, _ = store.load(second.json()['id'])
    assert set(first_graph) == set(second_graph)
    view = client.get(f"/api/datasets/{metadata['id']}/person-relationships").json()
    assert view['generation_status']['friends'] == 'generated'
    assert view['generation_status']['blood'] == 'generated'
    displayed = [r for r in view['relationships'] if r['type']['id'] == str(FRIEND)]
    assert len(displayed) == len(pairs(first_graph))
    assert all(r['category']['id'] == str(FOAF.knows) for r in displayed)
    assert set(client.get(f"/api/datasets/{metadata['id']}/tables").json()) == {
        'people', 'courses', 'communities', 'enrollment', 'teaching', 'membership'}


def test_fixed_degree_all_people_and_overlap_are_honored(client_and_store):
    client, store = client_and_store
    response = create(client, (1, 1))
    assert response.status_code == 201, response.text
    identifier = response.json()['id']
    graph, _ = store.load(identifier)
    people = set(graph.subjects(RDF.type, FOAF.Person))
    assert len(set(graph.subjects(RDF.type, STUDENT)) & set(graph.subjects(RDF.type, TEACHER))) == 1
    degrees = Counter(person for pair in pairs(graph) for person in pair)
    assert all(degrees[str(person)] == 1 for person in people)
    view = client.get(f'/api/datasets/{identifier}/person-relationships').json()
    assert len([r for r in view['relationships'] if r['type']['id'] == str(FRIEND)]) == 2


def test_zero_and_upper_bound_above_capacity_are_valid(client_and_store):
    client, store = client_and_store
    for bounds in ((0, 0), (0, 99)):
        response = create(client, bounds, students=1, teachers=0, overlapping_people=0)
        assert response.status_code == 201, response.text
        identifier = response.json()['id']
        graph, _ = store.load(identifier)
        assert pairs(graph) == set()
        view = client.get(f'/api/datasets/{identifier}/person-relationships').json()
        assert view['generation_status']['friends'] == 'generated'
        assert not [r for r in view['relationships'] if r['type']['id'] == str(FRIEND)]


def test_provably_impossible_bounds_report_error(client_and_store):
    client, _ = client_and_store
    for bounds, counts in (((2, 2), {'students': 2}), ((1, 1), {'students': 3})):
        response = create(client, bounds, teachers=0, overlapping_people=0, **counts)
        assert response.status_code == 422
        assert response.json()['detail']


def test_legacy_dataset_is_not_mistaken_for_generated_empty(client_and_store):
    client, store = client_and_store
    person = EX['person/legacy']
    graph = Graph()
    graph.add((person, RDF.type, FOAF.Person))
    graph.add((person, FOAF.name, Literal('legacy')))
    graph.serialize(destination=store.directory / 'old.ttl', format='turtle')
    (store.directory / 'old.json').write_text(
        json.dumps({'id': 'old', 'generator_version': '1.3.1'}), encoding='utf-8')
    response = client.get('/api/datasets/old/person-relationships')
    assert response.status_code == 200
    assert response.json()['generation_status']['friends'] == 'not_generated'
    (store.directory / 'old.json').write_text(json.dumps({'id': 'old'}), encoding='utf-8')
    assert client.get('/api/datasets/old/person-relationships').json()['generation_status']['friends'] == 'unknown'


def test_view_deduplicates_reverse_facts_and_keeps_other_relationships(client_and_store):
    client, store = client_and_store
    graph = Graph()
    a, b = EX['person/a'], EX['person/b']
    course, community = EX['course/one'], EX['community/one']
    for person in (a, b):
        graph.add((person, RDF.type, FOAF.Person))
        graph.add((person, RDF.type, STUDENT))
        graph.add((person, RDF.type, TEACHER))
        graph.add((person, FOAF.name, Literal(str(person).rsplit('/', 1)[-1])))
        graph.add((person, ENROLLED_IN, course))
        graph.add((community, FOAF.member, person))
    graph.add((course, RDF.type, AIISO.Course))
    graph.add((community, RDF.type, FOAF.Group))
    graph.add((a, FRIEND, b))
    graph.add((b, FRIEND, a))
    graph.add((a, FRIEND, a))
    graph.serialize(destination=store.directory / 'example.ttl', format='turtle')
    (store.directory / 'example.json').write_text(json.dumps({
        'id': 'example', 'generator_version': '1.4.0',
        'generation_status': {'friends': 'generated', 'blood': 'not_generated'},
    }), encoding='utf-8')
    result = client.get('/api/datasets/example/person-relationships').json()
    friendships = [r for r in result['relationships'] if r['type']['id'] == str(FRIEND)]
    assert len(friendships) == 1
    assert {p['id'] for p in friendships[0]['people']} == {str(a), str(b)}
    assert friendships[0]['category']['id'] == str(FOAF.knows)
    assert {r['type']['label'] for r in result['relationships']} >= {'共同修課', '共同社團'}
