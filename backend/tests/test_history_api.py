from pathlib import Path
from fastapi.testclient import TestClient
from app.datasets.store import DatasetStore
from app.main import create_app


def test_history_preserves_dataset_and_validation_versions(monkeypatch, tmp_path):
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    path = tmp_path / 'sample.ttl'
    original = source.read_bytes()
    path.write_bytes(original)
    (tmp_path / 'sample.json').write_text('{}')
    store = DatasetStore(tmp_path)
    client = TestClient(create_app(store))
    first_validation = client.post('/api/datasets/sample/validations').json()
    path.write_bytes(original + b'\n# changed')
    second_validation = client.post('/api/datasets/sample/validations').json()
    response = client.get('/api/datasets/sample/history').json()
    assert set(response['versions']) == {first_validation['version'], second_validation['version']}
    assert {x['id'] for x in response['history']} == {first_validation['id'], second_validation['id']}
    assert client.get(f"/api/datasets/sample/versions/{first_validation['version']}").json()['turtle'].encode() == original
    assert client.get('/api/datasets/sample/versions/not-a-version').status_code == 404
