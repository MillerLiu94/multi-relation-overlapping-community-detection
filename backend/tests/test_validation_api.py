from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from rdflib import Graph, RDF, URIRef
from app.generation import vocabulary as v
from app.http import routes
from app.main import app
from app.ontology.friends import FRIEND_OF


FIRST, SECOND = v.EX['person/0001'], v.EX['person/0002']
COURSE, CLUB = v.EX['course/0001'], v.EX['community/0001']


def test_validation_versions_and_history(monkeypatch, tmp_path):
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    path = tmp_path / 'sample.ttl'
    path.write_text(source.read_text(encoding='utf-8'), encoding='utf-8')
    (tmp_path / 'sample.json').write_text('{}', encoding='utf-8')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    client = TestClient(app)
    first = client.post('/api/datasets/sample/validations').json()
    assert first['passed']
    path.write_text(path.read_text(encoding='utf-8') + '''
<https://example.org/national-science/person/0001> a ex:Teacher, aiiso:Course ;
  ex:enrolledIn <https://example.org/missing> ; ex:field ex:unknown .
''', encoding='utf-8')
    current = client.get('/api/datasets/sample/validations').json()
    assert current['latest'] is None
    assert current['current_version'] != first['version']
    second = client.post('/api/datasets/sample/validations').json()
    assert not second['passed']
    assert {'overlapping_types', 'relation_target', 'attribute_value'} <= {i['code'] for i in second['issues']}
    history = client.get('/api/datasets/sample/validations').json()
    assert history['latest']['id'] == second['id']
    assert len(history['history']) == 2
    assert (tmp_path / 'versions' / 'sample' / (first['version'] + '.ttl')).is_file()
    path.write_text('invalid turtle [', encoding='utf-8')
    broken = client.post('/api/datasets/sample/validations').json()
    assert not broken['passed'] and broken['incomplete']
    assert broken['issues'][0]['code'] == 'unreadable'


def test_missing_source_is_recorded(monkeypatch, tmp_path):
    (tmp_path / 'sample.json').write_text('{}', encoding='utf-8')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    client = TestClient(app)
    result = client.post('/api/datasets/sample/validations').json()
    assert not result['passed'] and result['incomplete']
    assert result['issues'][0]['code'] == 'unreadable'
    assert client.get('/api/datasets/sample/validations').json()['latest']['id'] == result['id']


def validate_person_facts(monkeypatch, tmp_path, facts):
    fixture = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    graph = Graph().parse(fixture, format='turtle')
    for fact in facts:
        graph.add(fact)
    graph.serialize(destination=tmp_path / 'sample.ttl', format='turtle')
    (tmp_path / 'sample.json').write_text('{}', encoding='utf-8')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    response = TestClient(app).post('/api/datasets/sample/validations')
    assert response.status_code == 201
    return response.json()


@pytest.mark.parametrize(('facts', 'code', 'predicate'), [
    ([(FIRST, FRIEND_OF, FIRST)], 'person_relation_self', FRIEND_OF),
    ([(FIRST, FRIEND_OF, SECOND), (SECOND, FRIEND_OF, FIRST)], 'person_relation_duplicate', FRIEND_OF),
    ([(FIRST, v.EX.sharedCourseWith, SECOND)], 'person_relation_evidence', v.EX.sharedCourseWith),
    ([(FIRST, v.EX.sharedCommunityWith, SECOND)], 'person_relation_evidence', v.EX.sharedCommunityWith),
    ([(FIRST, v.BLOOD_RELATED_TO, URIRef('https://example.org/missing'))], 'relation_target', v.BLOOD_RELATED_TO),
    ([(FIRST, v.EX.sharedCourseWith, SECOND), (SECOND, v.ENROLLED_IN, COURSE)],
     'person_relation_evidence', v.EX.sharedCourseWith),
])
def test_invalid_person_relationships_fail_validation(monkeypatch, tmp_path, facts, code, predicate):
    result = validate_person_facts(monkeypatch, tmp_path, facts)
    assert not result['passed']
    matching = [issue for issue in result['issues'] if issue['code'] == code]
    assert [issue['predicate'] for issue in matching] == [str(predicate)]


def test_supported_person_relationships_pass_validation(monkeypatch, tmp_path):
    result = validate_person_facts(monkeypatch, tmp_path, [
        (SECOND, RDF.type, v.STUDENT), (SECOND, v.ENROLLED_IN, COURSE),
        (CLUB, v.FOAF.member, SECOND), (SECOND, v.EX.sharedCourseWith, FIRST),
        (FIRST, v.EX.sharedCommunityWith, SECOND), (SECOND, FRIEND_OF, FIRST),
        (FIRST, v.BLOOD_RELATED_TO, SECOND), (SECOND, v.BIOLOGICAL_PARENT_OF, FIRST),
    ])
    assert result['passed']
