import time
from pathlib import Path
from fastapi.testclient import TestClient
from app.http import routes
from app.main import app


def test_job_completes_and_persists_snapshot(monkeypatch, tmp_path):
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    (tmp_path / 'sample.ttl').write_bytes(source.read_bytes())
    (tmp_path / 'sample.json').write_text('{}')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    with TestClient(app) as client:
        validation = client.post('/api/datasets/sample/validations').json()
        job = client.post('/api/datasets/sample/jobs').json()
        assert job['version'] == validation['version']
        for _ in range(200):
            job = client.get('/api/datasets/sample/jobs').json()[0]
            if job['status'] not in ('waiting', 'running'):
                break
            time.sleep(.05)
        assert job['status'] == 'completed'
        result = client.get('/api/datasets/sample/lattices').json()
        assert result['version'] == validation['version']
        assert set(result['lattices']) == {'people', 'courses', 'communities'}


def test_waiting_cancel_deduplication_and_snapshot(monkeypatch, tmp_path):
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    for name in ('first', 'second', 'third'):
        (tmp_path / f'{name}.ttl').write_bytes(source.read_bytes())
        (tmp_path / f'{name}.json').write_text('{}')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    with TestClient(app) as client:
        for name in ('first', 'second', 'third'):
            client.post(f'/api/datasets/{name}/validations')
        first = client.post('/api/datasets/first/jobs').json()
        second = client.post('/api/datasets/second/jobs').json()
        duplicate = client.post('/api/datasets/second/jobs').json()
        third = client.post('/api/datasets/third/jobs').json()
        assert duplicate['id'] == second['id']
        assert third['status'] == 'waiting'
        cancelled = client.post(f"/api/datasets/third/jobs/{third['id']}/cancel").json()
        assert cancelled['status'] == 'cancelled' and cancelled['finished_at']
        (tmp_path / 'second.ttl').write_bytes(source.read_bytes() + b'\n# changed')
        for _ in range(300):
            job = client.get('/api/datasets/second/jobs').json()[0]
            if job['status'] not in ('waiting', 'running'):
                break
            time.sleep(.05)
        assert job['status'] == 'completed'
        assert client.get('/api/datasets/second/lattices').json()['version'] == second['version']
        assert client.get('/api/datasets/third/lattices').json() is None


def test_running_job_can_be_cancelled(monkeypatch, tmp_path):
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    (tmp_path / 'sample.ttl').write_bytes(source.read_bytes())
    (tmp_path / 'sample.json').write_text('{}')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    with TestClient(app) as client:
        client.post('/api/datasets/sample/validations')
        job = client.post('/api/datasets/sample/jobs').json()
        for _ in range(100):
            job = client.get('/api/datasets/sample/jobs').json()[0]
            if job['status'] == 'running':
                break
            time.sleep(.01)
        assert job['status'] == 'running'
        job = client.post(f"/api/datasets/sample/jobs/{job['id']}/cancel").json()
        assert job['status'] == 'cancelled' and job['reason'] and job['finished_at']
        time.sleep(.2)
        assert client.get('/api/datasets/sample/jobs').json()[0]['status'] == 'cancelled'
        assert client.get('/api/datasets/sample/lattices').json() is None


def test_restart_marks_running_interrupted_and_resumes_waiting(monkeypatch, tmp_path):
    import json
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    (tmp_path / 'sample.ttl').write_bytes(source.read_bytes())
    (tmp_path / 'sample.json').write_text('{}')
    store = routes.DatasetStore(tmp_path)
    monkeypatch.setattr(routes, 'store', store)
    from app.validation.history import run
    version = run(store, 'sample')['version']
    directory = tmp_path / 'jobs'
    directory.mkdir()
    common = dict(dataset_id='sample', version=version, created_at='2026-01-01',
                  started_at=None, finished_at=None, reason=None, result_id=None)
    for job_id, status in [('old', 'running'), ('queued', 'waiting')]:
        (directory / f'{job_id}.json').write_text(json.dumps(
            dict(common, id=job_id, status=status, stage=status)), encoding='utf-8')
    with TestClient(app) as client:
        for _ in range(200):
            jobs = {j['id']: j for j in client.get('/api/datasets/sample/jobs').json()}
            if jobs['queued']['status'] not in ('waiting', 'running'):
                break
            time.sleep(.05)
        assert jobs['old']['status'] == 'interrupted' and jobs['old']['reason']
        assert jobs['queued']['status'] == 'completed'
        assert client.get('/api/datasets/sample/lattices').json()['version'] == version


def test_failed_job_does_not_publish_a_partial_result(monkeypatch, tmp_path):
    import json
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    (tmp_path / 'sample.ttl').write_bytes(source.read_bytes())
    (tmp_path / 'sample.json').write_text('{}')
    store = routes.DatasetStore(tmp_path)
    monkeypatch.setattr(routes, 'store', store)
    from app.validation.history import run
    version = run(store, 'sample')['version']
    version = 'missing-snapshot'
    directory = tmp_path / 'jobs'
    directory.mkdir()
    job = dict(id='broken', dataset_id='sample', version=version, created_at='2026-01-01',
               status='waiting', stage='waiting', started_at=None, finished_at=None,
               reason=None, result_id=None)
    (directory / 'broken.json').write_text(json.dumps(job), encoding='utf-8')
    with TestClient(app) as client:
        for _ in range(200):
            job = client.get('/api/datasets/sample/jobs').json()[0]
            if job['status'] not in ('waiting', 'running'):
                break
            time.sleep(.05)
        assert job['status'] == 'failed' and job['reason']
        assert client.get('/api/datasets/sample/lattices').json() is None

def test_time_limit_stops_job_without_publishing(monkeypatch, tmp_path):
    from app.lattices import jobs
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    (tmp_path / 'sample.ttl').write_bytes(source.read_bytes())
    (tmp_path / 'sample.json').write_text('{}')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    monkeypatch.setattr(jobs, 'JOB_TIME_LIMIT_SECONDS', 0)
    with TestClient(app) as client:
        client.post('/api/datasets/sample/validations')
        client.post('/api/datasets/sample/jobs')
        for _ in range(200):
            job = client.get('/api/datasets/sample/jobs').json()[0]
            if job['status'] not in ('waiting', 'running'):
                break
            time.sleep(.05)
        assert job['status'] == 'stopped' and '上限' in job['reason']
        assert job['result_id'] is None and job['finished_at']
        assert client.get('/api/datasets/sample/lattices').json() is None

def test_silent_worker_failure_has_a_reason(monkeypatch, tmp_path):
    import subprocess
    import sys
    from app.lattices import jobs
    source = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    (tmp_path / 'sample.ttl').write_bytes(source.read_bytes())
    (tmp_path / 'sample.json').write_text('{}')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    launch = subprocess.Popen
    monkeypatch.setattr(jobs.subprocess, 'Popen', lambda *args, **kwargs: launch(
        [sys.executable, '-c', 'import os; os._exit(1)'], **kwargs))
    with TestClient(app) as client:
        client.post('/api/datasets/sample/validations')
        client.post('/api/datasets/sample/jobs')
        for _ in range(200):
            job = client.get('/api/datasets/sample/jobs').json()[0]
            if job['status'] not in ('waiting', 'running'):
                break
            time.sleep(.05)
        assert job['status'] == 'failed'
        assert '代碼 1' in job['reason']
        assert client.get('/api/datasets/sample/lattices').json() is None
