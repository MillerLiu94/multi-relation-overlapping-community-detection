"""File based persistence for generated RDF datasets."""
import os
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from rdflib import Graph

from ..errors import NotFoundError
from ..generation.config import ConfigurationError, GenerationConfig
from ..generation.generator import GENERATOR_VERSION, generate_rdf
from ..generation.community_names import naming_resources as community_resources
from ..generation.course_names import naming_resources as course_resources
from ..ontology.rule_history import LATEST_RULE_VERSION
from ..storage import Collection, Storage
from .metadata import display_metadata
from .snapshots import read_snapshot, snapshot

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


class DatasetStore:
    """Store each dataset as an independent Turtle and metadata pair."""

    def __init__(self, directory: Path | None = None):
        configured = directory or os.environ.get("DATASET_DIR") or DEFAULT_DATASET_DIR
        self._storage = Storage(configured)

    def collection(self, *segments: str) -> Collection:
        return self._storage.collection(*segments)

    def read_metadata(self, identifier: str) -> dict:
        return self._metadata(identifier)[1]

    def _metadata(self, identifier: str) -> tuple[Collection, dict]:
        if not identifier.isalnum():
            raise NotFoundError("找不到這份資料集。")
        root = self.collection()
        if not root.exists(f"{identifier}.json"):
            raise NotFoundError("找不到這份資料集。")
        return root, root.read_json(f"{identifier}.json")

    def create(self, config: GenerationConfig) -> dict:
        try:
            graph = generate_rdf(config)
        except ConfigurationError:
            raise
        except ValueError as error:
            raise ValueError(f"生成程序未完成，尚未證明設定不可能：{error}") from error
        identifier = uuid4().hex
        metadata = {"id": identifier, "created_at": datetime.now(timezone.utc).isoformat(),
                    "generator_version": GENERATOR_VERSION, "config": _config_dict(config),
                    "person_relationship_rule_version": LATEST_RULE_VERSION,
                    "generation_status": {"friends": "generated", "blood": "generated"},
                    "naming_resources": {**course_resources(), **community_resources()}}
        root = self.collection()
        root.write_bytes(f"{identifier}.ttl", graph.serialize(format="turtle").encode("utf-8"))
        root.write_json(f"{identifier}.json", metadata, indent=2)
        snapshot(self, identifier)
        return metadata

    def list(self) -> list[dict]:
        root = self.collection()
        entries = []
        for stem in root.names("*.json"):
            metadata = root.read_json(f"{stem}.json")
            metadata.setdefault("id", stem)
            entries.append(display_metadata(metadata))
        return sorted(entries, key=lambda item: item.get("created_at", ""), reverse=True)

    def load(self, identifier: str) -> tuple[Graph, dict]:
        root, metadata = self._metadata(identifier)
        if not root.exists(f"{identifier}.ttl"):
            raise NotFoundError("找不到這份資料集。")
        _, data, _ = snapshot(self, identifier)
        graph = Graph().parse(data=data, format="turtle")
        return graph, metadata

    def read_snapshot(self, identifier: str, version: str) -> bytes:
        return read_snapshot(self, identifier, version)
