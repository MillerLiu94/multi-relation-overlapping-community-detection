"""Execute a background inference job and publish its terminal state."""
import logging

from . import custom, equivalence, standard
from .job_records import finish_record, now, read_record, write_record

_logger = logging.getLogger(__name__)


def execute_job(runtime, collection, job, raw, schema, cancellation, source_result=None):
    key = (job["dataset_id"], job["id"])
    try:
        with runtime.lock:
            current = read_record(collection)
            if cancellation.is_set() or current.get("cancellation_requested"):
                finish_record(collection, "cancelled", "使用者取消推論工作。")
                return
            running = {**current, "status": "running", "started_at": now()}
            write_record(collection, "job.json", running)
        inputs = (raw, schema, job["data_base_iri"], job["whitelist"])
        if job["mode"] == "rdfs-with-custom-rules":
            result = custom.infer(*inputs, cancel_event=cancellation,
                                  rule_version=job["rule_version"])
        else:
            result = standard.infer(*inputs, cancel_event=cancellation)
        if source_result is not None:
            result["replay_comparison"] = equivalence.compare_results(
                source_result, result, job["replay_of"])
        with runtime.lock:
            current = read_record(collection)
            if current["status"] not in ("waiting", "running"):
                return
            if cancellation.is_set() or current.get("cancellation_requested"):
                finish_record(collection, "cancelled", "使用者取消推論工作。")
                return
            write_record(collection, "result.json", result)
            location = f'inference-jobs/{job["dataset_id"]}/{job["id"]}/result.json'
            write_record(collection, "job.json", {
                **current, "status": "completed", "finished_at": now(),
                "statistics": result["statistics"], "result_location": location,
                "replay_comparison": result.get("replay_comparison"),
                "reason": None, "cancellation_requested": False})
    except standard.InferenceCancelled:
        with runtime.lock:
            current = read_record(collection)
            if current["status"] in ("waiting", "running"):
                finish_record(collection, "cancelled", "使用者取消推論工作。")
    except Exception:
        _logger.exception("Standard RDFS job %s failed", job["id"])
        with runtime.lock:
            current = read_record(collection)
            if current["status"] in ("waiting", "running"):
                status = "cancelled" if cancellation.is_set() else "failed"
                reason = ("使用者取消推論工作。" if status == "cancelled" else
                          "無法讀取 RDF 或完成推論工作。")
                finish_record(collection, status, reason)
    finally:
        runtime.cleanup(key)
