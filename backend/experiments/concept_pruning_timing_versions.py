"""計時報告與驗收共用的列舉器與分群版本欄位。"""
from experiment_common import dict_or_empty

VERSION_SOURCES = {
    "enumerator_version": ("settings", "enumerator_version"),
    "candidate_clustering_version": (
        "distance", "candidate_clustering_version"),
    "candidate_clustering_rule": ("distance", "candidate_clustering_rule"),
    "clustering_algorithm_version": ("distance", "algorithm_version"),
    "candidate_rule": ("settings", "candidate_rule"),
}
REQUIRED_VERSION_FIELDS = (
    "enumerator_version",
    "candidate_clustering_version",
    "candidate_clustering_rule",
    "clustering_algorithm_version",
)


def version_info(context):
    context = dict_or_empty(context)
    sources = {
        "settings": dict_or_empty(context.get("settings")),
        "distance": dict_or_empty(context.get("distance")),
    }
    return {
        field: sources[section].get(source_field)
        for field, (section, source_field) in VERSION_SOURCES.items()
    }


def versions_recorded(versions):
    versions = dict_or_empty(versions)
    return all(
        isinstance(versions.get(field), str) and versions.get(field)
        for field in REQUIRED_VERSION_FIELDS)


def version_checks(context, result):
    versions = dict_or_empty(dict_or_empty(result).get("versions"))
    expected = version_info(context)
    return {
        "recorded_versions_match_context": all(
            versions.get(field) == expected.get(field)
            for field in VERSION_SOURCES
        ),
    }
