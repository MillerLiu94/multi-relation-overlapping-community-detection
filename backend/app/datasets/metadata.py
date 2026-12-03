"""Public provenance defaults for datasets with incomplete historical metadata."""

UNKNOWN = "unknown"
CONFIG_FIELDS = {
    "students", "teachers", "overlapping_people", "courses", "communities", "seed",
    "friends", "blood", "attributes", "relations",
}


def display_metadata(metadata: dict) -> dict:
    """Expose missing generation history as unknown without changing stored metadata."""
    result = dict(metadata)
    config = metadata.get("config")
    complete_config = isinstance(config, dict) and CONFIG_FIELDS <= config.keys()
    resources = metadata.get("naming_resources")
    complete_resources = isinstance(resources, dict) and {
        "courses", "communities",
    } <= resources.keys()
    result["provenance"] = {
        "generator_version": metadata.get("generator_version") or UNKNOWN,
        "config": config if complete_config else UNKNOWN,
        "seed": config.get("seed", UNKNOWN) if complete_config else UNKNOWN,
        "naming_resources": resources if complete_resources else UNKNOWN,
        "person_relationship_rule_version": metadata.get(
            "person_relationship_rule_version") or metadata.get("rule_version") or UNKNOWN,
        "generation_status": metadata.get("generation_status") or UNKNOWN,
        "created_at": metadata.get("created_at") or UNKNOWN,
    }
    return result
