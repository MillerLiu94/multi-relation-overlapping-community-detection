"""Persistent single-worker queue for initial lattice calculations."""
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from uuid import uuid4
from .service import save
from ..validation.history import history, snapshot

# Wall-clock budget for a complete three-lattice job; see docs/lattice-limits.md.
JOB_TIME_LIMIT_SECONDS = 10


def now():
    return datetime.now(timezone.utc).isoformat()


class JobQueue:
    def __init__(self, store):
        self.store = store
        self.directory = store.directory / 'jobs'
        self.directory.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.process = None
        self.active = None
        for job in self._all():
            if job['status'] == 'running':
                self._update(job, status='interrupted', stage='interrupted',
                             reason='後端重新啟動，計算已中斷。', finished_at=now())
        threading.Thread(target=self._loop, daemon=True).start()

    def _all(self):
        return sorted((json.loads(p.read_text(encoding='utf-8'))
                       for p in self.directory.glob('*.json')), key=lambda j: j['created_at'])

    def _update(self, job, **changes):
        job.update(changes)
        path = self.directory / (job['id'] + '.json')
        temp = path.with_suffix('.tmp')
        temp.write_text(json.dumps(job, ensure_ascii=False), encoding='utf-8')
        os.replace(temp, path)
        return job

    def list(self, identifier):
        snapshot(self.store, identifier)
        with self.lock:
            return list(reversed([j for j in self._all() if j['dataset_id'] == identifier]))

    def submit(self, identifier):
        with self.lock:
            checked = history(self.store, identifier)
            if not checked['latest'] or not checked['latest']['passed']:
                raise ValueError('目前資料版本必須先通過檢查。')
            version, data, problem = snapshot(self.store, identifier)
            if problem or version != checked['current_version']:
                raise ValueError('資料已變更，請重新檢查。')
            for job in self._all():
                if job['dataset_id'] == identifier and job['status'] in ('waiting', 'running'):
                    return job
            job = dict(id=uuid4().hex, dataset_id=identifier, version=version,
                       status='waiting', stage='waiting', created_at=now(),
                       started_at=None, finished_at=None, reason=None, result_id=None)
            return self._update(job)

    def cancel(self, identifier, job_id):
        with self.lock:
            job = next((j for j in self._all() if j['id'] == job_id and
                        j['dataset_id'] == identifier), None)
            if job is None:
                raise FileNotFoundError(job_id)
            if job['status'] in ('waiting', 'running'):
                if self.active == job_id and self.process:
                    self.process.terminate()
                    self.process.wait()
                self._update(job, status='cancelled', stage='cancelled',
                             reason='使用者取消計算。', finished_at=now())
            return job

    def cancel_dataset(self, identifier):
        with self.lock:
            for job in self._all():
                if job['dataset_id'] != identifier or job['status'] not in ('waiting', 'running'):
                    continue
                if self.active == job['id'] and self.process and self.process.poll() is None:
                    self.process.terminate()
                    self.process.wait()
                self._update(job, status='cancelled', stage='cancelled',
                             reason='資料集已刪除。', finished_at=now())

    def _loop(self):
        while True:
            with self.lock:
                waiting = next((j for j in self._all() if j['status'] == 'waiting'), None)
                if waiting:
                    try:
                        self._start(waiting)
                    except Exception as error:
                        self._update(waiting, status='failed', stage='failed',
                                     reason=str(error), finished_at=now())
                        self.active = None
                        waiting = None
            if waiting:
                self._monitor(waiting)
            else:
                time.sleep(.1)

    def _start(self, job):
        self.active = job['id']
        self._update(job, status='running', stage='checking', started_at=now())
        version = self.store.directory / 'versions' / job['dataset_id'] / (job['version'] + '.ttl')
        output = self.directory / (job['id'] + '.result')
        stage = self.directory / (job['id'] + '.stage')
        self.process = subprocess.Popen([sys.executable, '-m', 'app.lattices.worker',
                                         str(version.resolve()), str(output.resolve()), str(stage.resolve()), str(os.getpid())],
                                        cwd=str(__import__('pathlib').Path(__file__).resolve().parents[2]),
                                        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def _monitor(self, job):
        output = self.directory / (job['id'] + '.result')
        stage = self.directory / (job['id'] + '.stage')
        deadline = time.monotonic() + JOB_TIME_LIMIT_SECONDS
        while self.process.poll() is None:
            with self.lock:
                current = next(j for j in self._all() if j['id'] == job['id'])
                if current['status'] == 'running' and time.monotonic() >= deadline:
                    self.process.terminate()
                    self.process.wait()
                    self._update(current, status='stopped', stage='stopped', finished_at=now(),
                                 reason=f'計算超過 {JOB_TIME_LIMIT_SECONDS} 秒上限，未產生完整結果。')
                    break
                if current['status'] == 'running' and stage.exists():
                    value = stage.read_text(encoding='utf-8')
                    if value in ('people', 'courses', 'communities') and job['stage'] != value:
                        self._update(job, stage=value)
            time.sleep(.1)
        with self.lock:
            current = next(j for j in self._all() if j['id'] == job['id'])
            if current['status'] == 'running' and time.monotonic() >= deadline:
                self._update(current, status='stopped', stage='stopped', finished_at=now(),
                             reason=f'計算超過 {JOB_TIME_LIMIT_SECONDS} 秒上限，未產生完整結果。')
            if current['status'] == 'running':
                try:
                    if self.process.returncode != 0:
                        detail = self.process.stderr.read().decode('utf-8', errors='replace')[-2000:].strip()
                        raise RuntimeError(detail or f'計算程序異常結束（代碼 {self.process.returncode}）。')
                    lattices = json.loads(output.read_text(encoding='utf-8'))
                    result = save(self.store, job['dataset_id'], job['version'], lattices, job['id'])
                    self._update(current, status='completed', stage='completed', finished_at=now(), result_id=result['id'])
                except Exception as error:
                    self._update(current, status='failed', stage='failed', finished_at=now(), reason=str(error))
            output.unlink(missing_ok=True)
            stage.unlink(missing_ok=True)
            self.process = None
            self.active = None
