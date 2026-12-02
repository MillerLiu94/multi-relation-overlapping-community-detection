"""File based persistence for generated RDF datasets."""
import json
import os
import shutil
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from rdflib import Graph

from ..generation.config import GenerationConfig, config_from_mapping
from ..generation.generator import GENERATOR_VERSION, generate_rdf
from ..generation.community_names import naming_resources as community_resources
from ..generation.course_names import naming_resources as course_resources

DEFAULT_DATASET_DIR = Path(__file__).resolve().parents[3] / "data" / "datasets"


def _config_dict(config: GenerationConfig) -> dict:
    return {
        "students": config.students, "teachers": config.teachers,
        "overlapping_people": config.overlapping_people, "courses": config.courses,
        "communities": config.communities, "seed": config.seed,
        "friends": asdict(config.friends),
        "blood": asdict(config.blood),
        "attributes": {key: asdict(value) for key, value in config.attributes.items()},
        "relations": {key: {"source": asdict(value.source), "target": asdict(value.target)}
                      for key, value in config.relations.items()},
    }


def _config_from_dict(raw: dict) -> GenerationConfig:
    return config_from_mapping(raw)


class DatasetStore:
    """Store each dataset as an independent Turtle and metadata pair."""

    def __init__(self, directory: Path | None = None):
        configured = directory or os.environ.get("DATASET_DIR") or DEFAULT_DATASET_DIR
        self.directory = Path(configured)

    def create(self, config: GenerationConfig) -> dict:
        graph = generate_rdf(config)
        identifier = uuid4().hex
        from ..ontology.rule_history import LATEST_RULE_VERSION
        metadata = {"id": identifier, "created_at": datetime.now(timezone.utc).isoformat(),
                    "generator_version": GENERATOR_VERSION, "config": _config_dict(config),
                    "person_relationship_rule_version": LATEST_RULE_VERSION,
                    "generation_status": {"friends": "generated", "blood": "generated"},
                    "naming_resources": {**course_resources(), **community_resources()}}
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / f"{identifier}.ttl").write_text(
            graph.serialize(format="turtle"), encoding="utf-8")
        (self.directory / f"{identifier}.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        from ..validation.history import snapshot
        snapshot(self, identifier)
        return metadata

    def list(self) -> list[dict]:
        if not self.directory.exists():
            return []
        entries = [json.loads(path.read_text(encoding="utf-8"))
                   for path in self.directory.glob("*.json")]
        return sorted(entries, key=lambda item: item["created_at"], reverse=True)

    def load(self, identifier: str) -> tuple[Graph, dict]:
        if not identifier.isalnum():
            raise FileNotFoundError(identifier)
        metadata_path = self.directory / f"{identifier}.json"
        rdf_path = self.directory / f"{identifier}.ttl"
        if not metadata_path.is_file() or not rdf_path.is_file():
            raise FileNotFoundError(identifier)
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        from ..validation.history import snapshot
        _, data, _ = snapshot(self, identifier)
        graph = Graph().parse(data=data, format="turtle")
        return graph, metadata

    def load_config(self, metadata: dict) -> GenerationConfig:
        return _config_from_dict(metadata["config"])

    def delete(self, identifier: str) -> None:
        if not identifier.isalnum():
            raise FileNotFoundError(identifier)
        metadata = self.directory / f"{identifier}.json"
        rdf = self.directory / f"{identifier}.ttl"
        if not metadata.is_file() or not rdf.is_file():
            raise FileNotFoundError(identifier)
        metadata.unlink()
        rdf.unlink()
        for collection in ("versions", "validations", "lattices"):
            shutil.rmtree(self.directory / collection / identifier, ignore_errors=True)
