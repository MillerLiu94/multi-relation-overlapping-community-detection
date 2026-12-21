"""Persist and project inference job records."""
from datetime import datetime, timezone

from ..errors import NotFoundError

PRIVATE_FIELDS = {"data_version", "schema_id", "schema_version", "schema",
                  "data_base_iri", "engine", "rule_version", "whitelist", "statistics",
                  "result_location"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_record(collection, name="job.json"):
    try:
        return collection.read_json(name)
    except FileNotFoundError as error:
        raise NotFoundError("找不到指定的推論工作。") from error


def write_record(collection, name, record):
    collection.write_json(name, record)


def public_record(job):
    if job["status"] == "completed":
        return job
    return {key: value for key, value in job.items() if key not in PRIVATE_FIELDS}


def finish_record(collection, status, reason):
    current = read_record(collection)
    if current["status"] not in ("waiting", "running"):
        return current
    collection.delete("result.json")
    finished = {**current, "status": status, "finished_at": now(),
                "reason": reason, "statistics": None, "result_location": None,
                "cancellation_requested": False}
    write_record(collection, "job.json", finished)
    return finished
