"""Recreate a completed inference job from its pinned versions and settings."""
from . import custom_inference, standard_rdfs


def replay_completed(store, dataset_id, job_id):
    from . import inference_jobs
    source = inference_jobs.read_job(store, dataset_id, job_id)
    if source["status"] != "completed":
        raise ValueError("只有成功完成的工作可以重跑。")
    if not source.get("result_location"):
        raise ValueError(f"缺少工作 {job_id} 的已保存推論結果。")
    try:
        source_result = inference_jobs.read_result(store, dataset_id, job_id)
    except FileNotFoundError as error:
        raise ValueError(f"缺少工作 {job_id} 的已保存推論結果。") from error
    versions = ("data_version", "schema_id", "schema_version")
    missing = [name for name in versions if not source.get(name)]
    if missing:
        raise ValueError(f"工作記錄缺少版本資訊：{'、'.join(missing)}。")
    try:
        store.read_snapshot(dataset_id, source["data_version"])
    except (FileNotFoundError, ValueError) as error:
        raise ValueError(f"缺少資料集版本 {dataset_id}/{source['data_version']}。") from error
    try:
        schema, _ = standard_rdfs.schema_for(source["schema_id"], source["schema_version"])
    except FileNotFoundError as error:
        raise ValueError(f"缺少 Schema 版本 {source['schema_id']}/{source['schema_version']}。") from error
    if not standard_rdfs.same_inference_schema(schema, source.get("schema")):
        raise ValueError(f"缺少相符的 Schema 與外部公理版本 {source['schema_id']}/{source['schema_version']}。")
    if source.get("engine") != standard_rdfs.ENGINE:
        engine = source.get("engine") or {}
        raise ValueError(f"缺少引擎版本 {engine.get('name')} {engine.get('version')} 及其設定。")
    if source["mode"] == "rdfs-with-custom-rules" and (
            source.get("rule_version") not in custom_inference.RULES):
        raise ValueError(f"缺少自訂規則版本 {source.get('rule_version')}。")
    required = ("data_base_iri", "whitelist")
    missing = [key for key in required if key not in source]
    if missing:
        raise ValueError(f"工作缺少重跑所需設定：{'、'.join(missing)}。")
    settings = {key: source[key] for key in (*required, "engine", "rule_version")}
    settings.update(schema=source["schema"], replay_of=source["id"])
    return inference_jobs.submit(store, dataset_id, source["data_version"], source["schema_id"],
                                 source["schema_version"], source["mode"], settings, source_result)
