"""Atomic persistence and terminal state transitions for inference jobs."""
import json
import os
import re
from datetime import datetime, timezone
from threading import RLock


class InferenceJobState:
    private_fields = {"data_version", "schema_id", "schema_version", "schema",
                      "data_base_iri", "engine", "rule_version", "whitelist", "statistics",
                      "result_location"}

    def __init__(self):
        self.lock = RLock()
        self.active = set()
        self.futures = {}
        self.cancellations = {}

    @staticmethod
    def now():
        return datetime.now(timezone.utc).isoformat()

    def read(self, path):
        with self.lock:
            return json.loads(path.read_text(encoding="utf-8"))

    def write(self, path, record):
        temporary = path.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            with self.lock:
                os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)

    def public(self, job):
        if job["status"] == "completed":
            return job
        return {key: value for key, value in job.items() if key not in self.private_fields}

    def finish(self, path, status, reason):
        with self.lock:
            current = self.read(path)
            if current["status"] not in ("waiting", "running"):
                return current
            result = path.parent / "result.json"
            result.unlink(missing_ok=True)
            result.with_suffix(".tmp").unlink(missing_ok=True)
            finished = {**current, "status": status, "finished_at": self.now(),
                        "reason": reason, "statistics": None, "result_location": None,
                        "cancellation_requested": False}
            self.write(path, finished)
            return finished

    def cleanup(self, key):
        with self.lock:
            self.active.discard(key)
            self.futures.pop(key, None)
            self.cancellations.pop(key, None)

    def cancel(self, jobs_directory, job_id):
        if not re.fullmatch(r"[a-f0-9]{32}", job_id):
            raise FileNotFoundError(job_id)
        path = jobs_directory / job_id / "job.json"
        key = path.parent.resolve()
        with self.lock:
            job = self.read(path)
            if job["status"] not in ("waiting", "running"):
                return self.public(job)
            cancellation = self.cancellations.get(key)
            if cancellation:
                cancellation.set()
            future = self.futures.get(key)
            if future and future.cancel():
                job = self.finish(path, "cancelled", "使用者取消推論工作。")
                self.cleanup(key)
            elif not job.get("cancellation_requested"):
                job = {**job, "cancellation_requested": True, "reason": "正在取消推論工作。"}
                self.write(path, job)
            return self.public(job)
