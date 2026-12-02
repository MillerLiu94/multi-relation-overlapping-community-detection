"""Dataset API checks for shared-community evidence and source direction."""
import json

from fastapi.testclient import TestClient
from rdflib import Graph, Literal, RDF

from app.generation.vocabulary import AIISO, ENROLLED_IN, EX, FOAF
from app.http import routes
from app.main import app


def test_legacy_dataset_shared_community_evidence_is_recomputed(monkeypatch, tmp_path):
    graph = Graph()
    a, b, solo = (EX[f'person/{name}'] for name in ('a', 'b', 'solo'))
    c1, c2, c3 = (EX[f'community/{name}'] for name in ('c1', 'c2', 'c3'))
    course = EX['course/course']
    for person in (a, b, solo):
        graph.add((person, RDF.type, FOAF.Person))
        graph.add((person, FOAF.name, Literal(str(person).rsplit('/', 1)[-1])))
    for community in (c1, c2, c3):
        graph.add((community, RDF.type, FOAF.Group))
        graph.add((community, FOAF.name, Literal(str(community).rsplit('/', 1)[-1])))
    graph.add((course, RDF.type, AIISO.Course))
    graph.add((course, FOAF.name, Literal('course')))
    for community, person in ((c1, a), (c1, b), (c2, b), (c2, a), (c3, solo)):
        graph.add((community, FOAF.member, person))
    graph.add((a, ENROLLED_IN, course))
    graph.add((b, ENROLLED_IN, course))
    # A reverse-direction assertion and a non-group must not become evidence.
    graph.add((solo, FOAF.member, c1))
    graph.add((EX['not-a-group'], FOAF.member, a))
    graph.add((EX['not-a-group'], FOAF.member, solo))
    (tmp_path / 'old.json').write_text(json.dumps({'id': 'old', 'generator_version': '1.1.1'}), encoding='utf-8')
    graph.serialize(destination=tmp_path / 'old.ttl', format='turtle')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    client = TestClient(app)

    result = client.get('/api/datasets/old/person-relationships').json()
    assert result['rule_version'] == 'shared-participation-v1'
    assert result['historical_version'] == 'unknown'
    relationships = {item['type']['label']: item for item in result['relationships']}
    assert set(relationships) == {'共同社團', '共同修課'}
    shared = relationships['共同社團']
    assert [person['label'] for person in shared['people']] == ['a', 'b']
    assert shared['category']['label'] == '共同參與關係'
    assert [item['label'] for item in shared['evidence']] == ['c1', 'c2']
    assert [item['label'] for item in relationships['共同修課']['evidence']] == ['course']

    tables = client.get('/api/datasets/old/tables').json()
    assert set(tables) == {'people', 'courses', 'communities', 'enrollment', 'teaching', 'membership'}
    membership = tables['membership']
    assert membership['rows'] == ['a', 'b', 'solo']
    assert membership['columns'] == ['c1', 'c2', 'c3']
    assert membership['values'] == [[1, 1, 0], [1, 1, 0], [0, 0, 1]]
    assert (c1, FOAF.member, a) in graph and (a, FOAF.member, c1) not in graph
    assert client.get('/api/datasets/old/graph').status_code == 200

    graph.remove((c2, FOAF.member, b))
    graph.serialize(destination=tmp_path / 'old.ttl', format='turtle')
    changed = client.get('/api/datasets/old/person-relationships').json()['relationships']
    shared = next(item for item in changed if item['type']['label'] == '共同社團')
    assert [item['label'] for item in shared['evidence']] == ['c1']
    graph.remove((c1, FOAF.member, b))
    graph.serialize(destination=tmp_path / 'old.ttl', format='turtle')
    changed = client.get('/api/datasets/old/person-relationships').json()['relationships']
    assert [item['type']['label'] for item in changed] == ['共同修課']
