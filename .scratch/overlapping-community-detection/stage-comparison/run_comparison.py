"""Create and save reproducible A–E inference-stage community comparisons."""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from shutil import copyfile
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend"))

from fastapi.testclient import TestClient

from app.datasets.store import DatasetStore
from app.http import routes
from app.main import app

FIXTURES = ROOT / "backend" / "tests" / "fixtures"
OUTPUT = Path(__file__).resolve().parent / "runs"
CASES = (("aecommunity", "aecommunity.ttl", "aecommunity.json"),
         ("aecommunitySibling", "aecommunity-sibling.ttl", "aecommunity-sibling.json"))


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _completed(client, url):
    for _ in range(400):
        response = client.get(url)
        response.raise_for_status()
        job = response.json()
        if job["status"] not in ("waiting", "running"):
            if job["status"] != "completed":
                raise RuntimeError(f"Inference job {job['id']} ended as {job['status']}.")
            return job
        time.sleep(0.05)
    raise TimeoutError(f"Inference job did not finish: {url}")


def _run_case(client, dataset_id, ttl_name, metadata_name, store_dir, schema):
    copyfile(FIXTURES / ttl_name, store_dir / f"{dataset_id}.ttl")
    copyfile(FIXTURES / metadata_name, store_dir / f"{dataset_id}.json")
    validation_url = f"/api/datasets/{dataset_id}/validations"
    validation = client.post(validation_url)
    validation.raise_for_status()
    validation_record = validation.json()
    if not validation_record["passed"]:
        raise RuntimeError(f"Validation failed for {dataset_id}: {validation_record}")

    jobs = f"/api/datasets/{dataset_id}/inference-jobs"
    submitted = client.post(jobs, json={
        "data_version": validation_record["version"],
        "schema_id": schema["id"], "schema_version": schema["version"],
        "mode": "rdfs-with-custom-rules",
    })
    submitted.raise_for_status()
    job_id = submitted.json()["id"]
    job = _completed(client, f"{jobs}/{job_id}")
    comparison = client.get(f"{jobs}/{job_id}/stage-community-comparison",
                            params=[("stage", stage) for stage in ("S0", "S1", "S2")])
    comparison.raise_for_status()
    result = comparison.json()
    case_dir = OUTPUT / RUN_ID / "cases" / dataset_id
    _write(case_dir / "comparison.json", result)
    return {"dataset_id": dataset_id, "data_version": validation_record["version"],
            "validation_id": validation_record["id"], "inference_job_id": job_id,
            "job_status": job["status"],
            "job_record": f"records/inference-jobs/{dataset_id}/{job_id}/job.json",
            "inference_result": f"records/inference-jobs/{dataset_id}/{job_id}/result.json",
            "comparison": f"cases/{dataset_id}/comparison.json"}


RUN_ID = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]


def main():
    store_dir = OUTPUT / RUN_ID / "records"
    routes.store = DatasetStore(store_dir)
    with TestClient(app) as client:
        schemas = client.get("/api/inference-schemas")
        schemas.raise_for_status()
        schema = schemas.json()[0]
        cases = [_run_case(client, *case, store_dir, schema) for case in CASES]
    manifest = {"created_at": datetime.now(timezone.utc).isoformat(),
                "run_id": RUN_ID, "store": "records", "inference_mode": "rdfs-with-custom-rules",
                "stages": ["S0", "S1", "S2"], "schema": schema,
                "cases": cases}
    _write(OUTPUT / RUN_ID / "manifest.json", manifest)
    print(OUTPUT / RUN_ID / "manifest.json")


if __name__ == "__main__":
    main()
