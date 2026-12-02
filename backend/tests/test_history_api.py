from pathlib import Path
import json
import time
from fastapi.testclient import TestClient
from app.http import routes
from app.main import app


def test_history_preserves_versions_and_complete_results(monkeypatch, tmp_path):
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    path = tmp_path / 'sample.ttl'
    original = source.read_bytes()
    path.write_bytes(original)
    (tmp_path / 'sample.json').write_text('{}')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    client = TestClient(app)
    first_validation = client.post('/api/datasets/sample/validations').json()
    def calculate():
        job = client.post('/api/datasets/sample/jobs').json()
        for _ in range(200):
            current = next(j for j in client.get('/api/datasets/sample/jobs').json() if j['id'] == job['id'])
            if current['status'] not in ('waiting', 'running'):
                break
            time.sleep(.05)
        assert current['status'] == 'completed'
        return client.get('/api/datasets/sample/lattices').json()
    first = calculate()
    second = calculate()
    assert first['id'] != second['id'] and first['version'] == second['version']
    path.write_bytes(original + b'\n# changed')
    second_validation = client.post('/api/datasets/sample/validations').json()
    folder = tmp_path / 'lattices' / 'sample'
    (folder / 'partial.json').write_text(json.dumps({'id': 'partial', 'version': first['version'],
        'created_at': '9999', 'lattices': {'people': {'concepts': []}}}))
    (folder / 'failed.json').write_text(json.dumps({**first, 'id': 'failed'}))
    jobs = tmp_path / 'jobs'
    jobs.mkdir(exist_ok=True)
    (jobs / 'failed.json').write_text(json.dumps({'id': 'failed', 'dataset_id': 'sample', 'created_at': '2000', 'status': 'failed', 'result_id': 'failed'}))
    response = client.get('/api/datasets/sample/history').json()
    assert set(response['versions']) == {first_validation['version'], second_validation['version']}
    assert {x['id'] for x in response['history']} == {first_validation['id'], second_validation['id']}
    assert {x['id'] for x in response['results']} == {first['id'], second['id']}
    assert client.get(f"/api/datasets/sample/versions/{first['version']}").json()['turtle'].encode() == original
    assert client.get('/api/datasets/sample/versions/not-a-version').status_code == 404
