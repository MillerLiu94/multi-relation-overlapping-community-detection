from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class CountRange:
    minimum: int
    maximum: int


@dataclass(frozen=True)
class DegreeBounds:
    source: CountRange = CountRange(0, 10)
    target: CountRange = CountRange(0, 10)


@dataclass(frozen=True)
class GenerationConfig:
    students: int = 10
    teachers: int = 3
    overlapping_people: int = 1
    courses: int = 5
    communities: int = 3
    seed: int = 42
    friends: CountRange = CountRange(0, 3)
    blood: CountRange = CountRange(0, 2)
    attributes: Mapping[str, CountRange] = field(default_factory=lambda: {
        "person_interests": CountRange(1, 3),
        "person_expertise": CountRange(1, 2),
        "course_fields": CountRange(1, 2),
        "course_methods": CountRange(1, 2),
        "community_themes": CountRange(1, 2),
        "community_activities": CountRange(1, 2),
    })
    relations: Mapping[str, DegreeBounds] = field(default_factory=lambda: {
        "enrollment": DegreeBounds(),
        "teaching": DegreeBounds(),
        "membership": DegreeBounds(),
    })

    @property
    def people(self) -> int:
        return self.students + self.teachers - self.overlapping_people


class ConfigurationError(ValueError):
    """A generation configuration cannot describe a valid dataset."""


def config_from_mapping(raw: Mapping[str, Any]) -> GenerationConfig:
    """Build and validate a config from API or persisted JSON data."""
    defaults = GenerationConfig()
    attributes = raw.get("attributes")
    relations = raw.get("relations")
    parsed_attributes = ({key: CountRange(**value) for key, value in attributes.items()}
                         if attributes else defaults.attributes)
    parsed_relations = ({key: DegreeBounds(CountRange(**value["source"]),
                                           CountRange(**value["target"]))
                         for key, value in relations.items()}
                        if relations else defaults.relations)
    config = GenerationConfig(
        students=raw.get("students", defaults.students),
        teachers=raw.get("teachers", defaults.teachers),
        overlapping_people=raw.get("overlapping_people", defaults.overlapping_people),
        courses=raw.get("courses", defaults.courses),
        communities=raw.get("communities", defaults.communities),
        seed=raw.get("seed", defaults.seed),
        friends=CountRange(**raw["friends"]) if raw.get("friends") is not None else defaults.friends,
        blood=CountRange(**raw["blood"]) if raw.get("blood") is not None else defaults.blood,
        attributes=parsed_attributes,
        relations=parsed_relations,
    )
    validate_config(config)
    return config


def _check_range(name: str, value: CountRange, capacity: int) -> None:
    if value.minimum < 0 or value.maximum < value.minimum:
        raise ConfigurationError(f"{name} must satisfy 0 <= minimum <= maximum.")
    if value.maximum > capacity:
        raise ConfigurationError(f"{name}.maximum ({value.maximum}) exceeds its {capacity} distinct options.")


def _check_relation(name: str, bounds: DegreeBounds, sources: int, targets: int) -> None:
    s, t = bounds.source, bounds.target
    for side, item, capacity in (("source", s, targets), ("target", t, sources)):
        if item.minimum < 0 or item.maximum < item.minimum or item.minimum > capacity:
            raise ConfigurationError(f"{name}.{side} degree limits are invalid for capacity {capacity}.")
    low_edges = max(s.minimum * sources, t.minimum * targets)
    high_edges = min(s.maximum * sources, t.maximum * targets, sources * targets)
    if low_edges > high_edges:
        raise ConfigurationError(f"{name} degree limits cannot be satisfied by {sources} sources and {targets} targets.")


def validate_config(config: GenerationConfig) -> None:
    counts = (config.students, config.teachers, config.overlapping_people,
              config.courses, config.communities, config.seed)
    if any(not isinstance(value, int) or value < 0 for value in counts):
        raise ConfigurationError("Counts and seed must be non-negative integers.")
    if config.overlapping_people > min(config.students, config.teachers):
        raise ConfigurationError("Overlapping people cannot exceed either the student or teacher count.")
    from .blood_relations import validate_blood_bounds
    from .friendships import validate_friend_bounds
    validate_friend_bounds(config.people, config.friends)
    validate_blood_bounds(config.people, config.blood)
    capacities = {"person_interests": 6, "person_expertise": 5,
                  "course_fields": 6, "course_methods": 3,
                  "community_themes": 6, "community_activities": 4}
    for name, limit in capacities.items():
        if name not in config.attributes:
            raise ConfigurationError(f"Missing attribute range: {name}.")
        _check_range(name, config.attributes[name], limit)
    shapes = {"enrollment": (config.students, config.courses),
              "teaching": (config.teachers, config.courses),
              "membership": (config.people, config.communities)}
    for name, (sources, targets) in shapes.items():
        if name not in config.relations:
            raise ConfigurationError(f"Missing relation bounds: {name}.")
        _check_relation(name, config.relations[name], sources, targets)
