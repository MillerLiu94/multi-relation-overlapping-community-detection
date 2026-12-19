"""計時量測與重跑執行的會議摘要。"""
import os
from pathlib import Path

from _locations import ROOT
from concept_pruning_timing_stats import DURATION_STAGES
from experiment_common import dict_or_empty

STAGE_LABELS = {
    "concept_generation": "概念生成",
    "candidate_filtering": "候選篩選",
    "clustering": "分群",
    "total": "三階段合計",
}
GROUP_LABELS = {"unpruned": "未剪枝組", "pruned": "剪枝組"}


def _ms(seconds):
    return f"{seconds * 1000:.3f}"


def _relative_link(path_text, run_dir):
    if run_dir is None:
        return path_text
    target = Path(path_text)
    if not target.is_absolute():
        target = ROOT / target
    try:
        return Path(os.path.relpath(target, run_dir)).as_posix()
    except ValueError:
        return target.as_posix()


def _checks_text(checks):
    failed = [key for key, value in (checks or {}).items() if not value]
    if failed:
        return f"未通過（{'、'.join(failed)}）"
    return f"全部通過（{len(checks or {})} 項）"


def _reference_lines(result, run_dir):
    context = result["context"]
    references = result["references"]
    unpruned = references["unpruned_result"]
    records = references["pruning_records"]
    timing_input = dict_or_empty(result.get("timing_input"))
    versions = dict_or_empty(result.get("versions"))
    environment = dict_or_empty(result.get("environment"))
    records_link = _relative_link(records.get("path"), run_dir)
    unpruned_link = _relative_link(unpruned.get("path"), run_dir)
    return [
        "## 封存輸入、版本與報告參照", "",
        f"- 封存脈絡：[{context.get('path')}]({context.get('path')})"
        f"（sha256 `{context.get('sha256')}`）；計時輸入 `{timing_input.get('selected_key')}`"
        f"（資料集 `{timing_input.get('dataset_id')}`；資料版本 "
        f"`{timing_input.get('data_version')}`）。",
        f"- 未剪枝結果：[{unpruned.get('path')}]({unpruned_link})"
        f"（sha256 `{unpruned.get('sha256')}`）。",
        f"- 剪枝紀錄：[pruning-records.json]({records_link})"
        f"（sha256 `{records.get('sha256')}`）。",
        f"- 列舉器版本 `{versions.get('enumerator_version')}`；候選內分群版本 "
        f"`{versions.get('candidate_clustering_version')}`；分群規則 "
        f"`{versions.get('candidate_clustering_rule')}`；分群演算法版本 "
        f"`{versions.get('clustering_algorithm_version')}`。",
        f"- 執行環境：Python {environment.get('python_version')}"
        f"（{environment.get('python_implementation')}）、"
        f"{environment.get('platform')}。",
        "",
    ]


def _procedure_lines(result):
    measurement = result["measurement"]
    summary = measurement["summary"]
    verification = result["verification"]
    comparison = verification["pruning_comparison"]
    groups = comparison["groups"]
    lines = [
        "## 量測流程與分支計數", "",
        f"- 兩組共用同一封存脈絡、距離矩陣與分群設定；每組各暖機 1 次"
        f"（共 {len(measurement['warmup']['order'])} 次暖機執行），再執行 "
        f"{len(measurement['pairs'])} 對有效量測。相鄰兩對由不同組先執行，"
        "逐對執行順序見「逐次量測」。",
        f"- 資料載入、正確性核對與報告寫檔在計時區間之外；成對耗時差為"
        f"未剪枝減剪枝（`{summary['difference_rule']}`，單位為秒，"
        "正值表示剪枝較快）；四分位距採線性內插四分位數。",
    ]
    for name in ("unpruned", "pruned"):
        counts = groups[name]["enumeration"]["counts"]
        lines.append(
            f"- {GROUP_LABELS[name]}分支計數：保留概念 "
            f"{counts['retained_concepts']}；走訪分支 "
            f"{counts['visited_branches']}；剪除分支 "
            f"{counts['pruned_branches']}。")
    lines.append("")
    return lines


def _statistics_lines(result):
    summary = result["measurement"]["summary"]
    lines = [
        "## 統計摘要（成對耗時差，毫秒）", "",
        "| 階段 | 中位數 | Q1 | Q3 | 四分位距 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for stage in DURATION_STAGES:
        row = summary["stages"][stage]
        lines.append(
            f"| {STAGE_LABELS[stage]} | {_ms(row['median'])} | "
            f"{_ms(row['q1'])} | {_ms(row['q3'])} | {_ms(row['iqr'])} |")
    lines.append("")
    return lines


def _pair_lines(result):
    lines = [
        "## 逐次量測（毫秒）", "",
        "| 對次 | 執行順序 | 組別 | 概念生成 | 候選篩選 | 分群 | 合計 "
        "| 保留概念 | 走訪分支 | 剪除分支 |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for pair in result["measurement"]["pairs"]:
        order_text = "→".join(pair["order"])
        for name in pair["order"]:
            run = pair["runs"][name]
            durations = run["durations"]
            counts = run["counts"]
            lines.append(
                f"| {pair['pair']} | `{order_text}` | {GROUP_LABELS[name]} | "
                f"{_ms(durations['concept_generation'])} | "
                f"{_ms(durations['candidate_filtering'])} | "
                f"{_ms(durations['clustering'])} | "
                f"{_ms(durations['total'])} | "
                f"{counts['retained_concepts']} | "
                f"{counts['visited_branches']} | "
                f"{counts['pruned_branches']} |")
    lines.append("")
    return lines


def _verification_lines(result):
    verification = result["verification"]
    pruning = verification.get("pruning_comparison") or {}
    baseline = verification.get("baseline_comparison") or {}
    lines = [
        "## 核對與驗收", "",
        f"- 兩組達門檻概念、候選、社群、重疊成員與來源比對："
        f"{_checks_text(pruning.get('checks'))}。",
        f"- 與封存未剪枝結果及分支計數比對："
        f"{_checks_text(baseline.get('checks'))}。",
    ]
    rerun = result.get("rerun_comparison")
    if isinstance(rerun, dict):
        source = result.get("source_record") or {}
        lines.append(
            f"- 重跑比對（來源執行 `{rerun.get('source_run_id')}`；來源脈絡 "
            f"`{source.get('context', {}).get('sha256')}`）："
            f"{_checks_text(rerun.get('checks'))}。")
    acceptance = result["acceptance"]
    lines.append(
        f"- 整體驗收：{'通過' if acceptance['passed'] else '未通過'}；"
        f"{_checks_text(acceptance['checks'])}。")
    lines.append(f"- 另存重跑命令：`{result['rerun_command']}`。")
    return lines


def meeting_summary(result, run_dir=None):
    is_rerun = isinstance(result.get("rerun_comparison"), dict)
    lines = [
        ("# 一輪 RCA 縮放後 Apriori 剪枝：10 對交替量測重跑"
         if is_rerun else
         "# 一輪 RCA 縮放後 Apriori 剪枝：10 對交替量測"), "",
        f"重跑封存脈絡：`{result['rerun_command']}`", "",
        f"執行識別：`{result['run_id']}`；建立時間：`{result['created_at']}`；"
        f"整體驗收：{'通過' if result['acceptance']['passed'] else '未通過'}。", "",
        "完整設定見 [settings.json](settings.json)，可機讀結果見 "
        "[result.json](result.json)，封存脈絡見 [context.json](context.json)，"
        "剪枝紀錄見 [pruning-records.json](pruning-records.json)，"
        "執行清單見 [manifest.json](manifest.json)。", "",
    ]
    lines.extend(_reference_lines(result, run_dir))
    lines.extend(_procedure_lines(result))
    lines.extend(_statistics_lines(result))
    lines.extend(_pair_lines(result))
    lines.extend(_verification_lines(result))
    return "\n".join(lines).rstrip() + "\n"
