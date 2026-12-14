"""Versioned, deterministic name composition and dataset-local allocation."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import chain, count, product
import json
from typing import Iterator

RULE_VERSION = "composed-names-v2"


@dataclass(frozen=True)
class NamingRule:
    initial: tuple[str, ...]
    stem: str
    topics: tuple[str, ...]
    forms: tuple[str, ...]

    def candidates(self) -> Iterator[str]:
        yield from self.initial
        # Compose complete phrases, keeping neighbouring topics distinct.
        for depth in count(1):
            for topics, form in product(product(self.topics, repeat=depth), self.forms):
                if any(left == right for left, right in zip(topics, topics[1:])):
                    continue
                yield f"{self.stem}{'與'.join(topics)}{form}"

    def accepts(self, name: str) -> bool:
        if name in self.initial:
            return True
        prefix = self.stem
        if not name.startswith(prefix):
            return False
        phrase = name[len(prefix):]
        for form in self.forms:
            if phrase.endswith(form):
                topics = phrase[:-len(form)].split("與")
                if (all(value in self.topics for value in topics)
                        and all(left != right for left, right in zip(topics, topics[1:]))):
                    return True
        return False


class UniqueNames:
    """Allocate across rules, skipping both initial and composed collisions."""

    def __init__(self):
        self.used: set[str] = set()
        self.streams: dict[tuple[NamingRule, ...], Iterator[str]] = {}

    def allocate(self, rules: tuple[NamingRule, ...]) -> str:
        if not rules:
            raise ValueError("At least one naming rule is required.")
        if rules not in self.streams:
            initial = chain.from_iterable(rule.initial for rule in rules)
            self.streams[rules] = chain(initial, rules[0].candidates())
        for name in self.streams[rules]:
            if name not in self.used:
                self.used.add(name)
                return name
        raise ValueError("Naming rules must provide composed candidates.")


def resource_metadata(catalog_version: str, rules, neutral: NamingRule | None = None) -> dict:
    catalog = {str(value): asdict(rule) for value, rule in rules.items()}
    if neutral is not None:
        catalog["neutral"] = asdict(neutral)
    encoded = json.dumps(catalog, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return {"catalog_version": catalog_version, "rule_version": RULE_VERSION,
            "sha256": sha256(encoded).hexdigest()}
