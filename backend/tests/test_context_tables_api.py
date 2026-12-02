from pathlib import Path
from fastapi.testclient import TestClient
from app.http import routes
from app.main import app


def test_tables_identify_entities_and_keep_unrelated_people(monkeypatch, tmp_path):
    fixture = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    data = fixture.read_text(encoding='utf-8')
    data += '''\n<https://example.org/national-science/person/0003> a foaf:Person ; foaf:name "林小明" .
<https://example.org/national-science/person/0004> a foaf:Person .
<https://example.org/national-science/person/0001> ex:enrolledIn <https://example.org/national-science/course/0001> .\n'''
    (tmp_path / 'sample.ttl').write_text(data, encoding='utf-8')
    (tmp_path / 'sample.json').write_text('{}', encoding='utf-8')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    response = TestClient(app).get('/api/datasets/sample/tables')
    assert response.status_code == 200
    tables = response.json()
    people = tables['people']['row_entities']
    assert [p['label'] for p in people] == ['林小明', '陳老師', '林小明', people[3]['uri']]
    assert len({p['uri'] for p in people}) == 4
    assert people[3]['label'] == people[3]['uri']
    assert tables['enrollment']['values'] == [[1], [0], [0], [0]]
    assert tables['teaching']['values'] == [[0], [1], [0], [0]]
    assert tables['membership']['values'] == [[1], [0], [0], [0]]
    assert tables['enrollment']['column_entities'][0]['label'] == '知識表示'
    assert any(all(row[i] == 0 for row in tables['people']['values'])
               for i in range(len(tables['people']['columns'])))
