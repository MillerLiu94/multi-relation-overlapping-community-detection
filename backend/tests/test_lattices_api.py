from pathlib import Path
import time
import pytest
from fastapi.testclient import TestClient
from app.http import routes
from app.main import app


def test_initial_lattices_require_current_validation_and_persist(monkeypatch, tmp_path):
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    path = tmp_path / 'sample.ttl'
    path.write_bytes(source.read_bytes())
    (tmp_path / 'sample.json').write_text('{}')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    client = TestClient(app)
    url = '/api/datasets/sample/lattices'
    assert client.post('/api/datasets/sample/jobs').status_code == 409
    validation = client.post('/api/datasets/sample/validations').json()
    result = client.post('/api/datasets/sample/jobs')
    assert result.status_code == 202
    for _ in range(200):
        job = client.get('/api/datasets/sample/jobs').json()[0]
        if job['status'] not in ('waiting', 'running'):
            break
        time.sleep(.05)
    assert job['status'] == 'completed'
    result = client.get(url).json()
    assert result['version'] == validation['version']
    assert set(result['lattices']) == {'people', 'courses', 'communities'}
    tables = client.get('/api/datasets/sample/tables').json()
    for name, lattice in result['lattices'].items():
        assert lattice['concepts']
        assert set(lattice['concepts'][-1]['objects']) == {e['uri'] for e in tables[name]['row_entities']}
        assert all(set(c['attributes']) <= set(tables[name]['columns']) for c in lattice['concepts'])
    assert client.get(url).json() == result
    path.write_bytes(path.read_bytes() + b'\n# change')
    assert client.post('/api/datasets/sample/jobs').status_code == 409


def test_hand_calculated_lattice_keeps_empty_and_duplicate_objects():
    from app.formal_contexts.tables import BinaryTable
    from app.lattices.service import build
    table = BinaryTable(['a', 'b', 'c', 'd'], ['x', 'y', 'never'],
                        [[1, 0, 0], [0, 1, 0], [1, 0, 0], [0, 0, 0]],
                        [{'uri': x} for x in 'abcd'])
    concepts = build(table)['concepts']
    by_sets = {(tuple(c['objects']), tuple(c['attributes'])): c for c in concepts}
    assert set(by_sets) == {((), ('x', 'y', 'never')), (('a', 'c'), ('x',)),
                            (('b',), ('y',)), (('a', 'b', 'c', 'd'), ())}
    bottom = by_sets[((), ('x', 'y', 'never'))]
    top = by_sets[(('a', 'b', 'c', 'd'), ())]
    middle = [by_sets[(('a', 'c'), ('x',))], by_sets[(('b',), ('y',))]]
    assert set(bottom['upper']) == {c['id'] for c in middle}
    assert set(top['lower']) == {c['id'] for c in middle}
    assert all(c['upper'] == [top['id']] and c['lower'] == [bottom['id']] for c in middle)


def test_failed_computation_does_not_save_partial_results(monkeypatch, tmp_path):
    from app.lattices import service
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    (tmp_path / 'sample.ttl').write_bytes(source.read_bytes())
    (tmp_path / 'sample.json').write_text('{}')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    client = TestClient(app, raise_server_exceptions=False)
    client.post('/api/datasets/sample/validations')
    original = service.build
    calls = []
    def fail_second(table):
        calls.append(table)
        if len(calls) == 2:
            raise RuntimeError('calculation failed')
        return original(table)
    monkeypatch.setattr(service, 'build', fail_second)
    with pytest.raises(RuntimeError):
        service.create(routes.store, 'sample')
    assert client.get('/api/datasets/sample/lattices').json() is None


def test_hand_calculated_lattice_through_json(monkeypatch, tmp_path):
    from app.formal_contexts.tables import BinaryTable
    from app.lattices import service
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    (tmp_path / 'sample.ttl').write_bytes(source.read_bytes())
    (tmp_path / 'sample.json').write_text('{}')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    client = TestClient(app)
    client.post('/api/datasets/sample/validations')
    table = BinaryTable(['a', 'b'], ['x', 'y'], [[1, 0], [0, 1]],
                        [{'uri': 'a'}, {'uri': 'b'}])
    monkeypatch.setattr(service, 'convert_dataset', lambda graph: dict.fromkeys(
        ['people', 'courses', 'communities'], table))
    result = service.create(routes.store, 'sample')
    for lattice in result['lattices'].values():
        concepts = lattice['concepts']
        assert [(c['objects'], c['attributes'], c['upper'], c['lower']) for c in concepts] == [
            ([], ['x', 'y'], [1, 2], []), (['a'], ['x'], [3], [0]),
            (['b'], ['y'], [3], [0]), (['a', 'b'], [], [], [1, 2])]
