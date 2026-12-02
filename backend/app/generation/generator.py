import random

from faker import Faker
from rdflib import Graph, Literal, RDF, URIRef

from .config import DegreeBounds, GenerationConfig, validate_config
from .blood_relations import blood_edges
from .friendships import friendship_edges
from .community_names import assign_community_names
from .course_names import assign_course_names
from .name_checks import validate_generated_names
from .vocabulary import (ACTIVITY, AIISO, COMMUNITY, COMMUNITY_TYPE, DIFFICULTY,
                         ENROLLED_IN, EX, EXPERTISE, FIELD, FOAF, INTEREST,
                         OPTIONS, STUDENT, TEACHER, TEACHES_COURSE,
                         TEACHING_METHOD, THEME, BLOOD_RELATED_TO)

GENERATOR_VERSION = "1.5.0"
PREDICATES = {"person_interests": INTEREST, "person_expertise": EXPERTISE,
              "course_fields": FIELD, "course_methods": TEACHING_METHOD,
              "community_themes": THEME, "community_activities": ACTIVITY}


def _relation_edges(sources: list[URIRef], targets: list[URIRef], bounds: DegreeBounds,
                    rng: random.Random) -> set[tuple[URIRef, URIRef]]:
    if not sources or not targets:
        return set()
    max_s, max_t = min(bounds.source.maximum, len(targets)), min(bounds.target.maximum, len(sources))
    for _ in range(300):
        edges: set[tuple[URIRef, URIRef]] = set()
        source_degree, target_degree = dict.fromkeys(sources, 0), dict.fromkeys(targets, 0)
        candidates = [(s, t) for s in sources for t in targets]
        rng.shuffle(candidates)
        for source, target in candidates:
            s_need = source_degree[source] < bounds.source.minimum
            t_need = target_degree[target] < bounds.target.minimum
            if (s_need or t_need) and source_degree[source] < max_s and target_degree[target] < max_t:
                edges.add((source, target))
                source_degree[source] += 1
                target_degree[target] += 1
        if (min(source_degree.values()) < bounds.source.minimum or
                min(target_degree.values()) < bounds.target.minimum):
            continue
        for source, target in candidates:
            if (source, target) not in edges and source_degree[source] < max_s and target_degree[target] < max_t:
                if rng.random() < 0.35:
                    edges.add((source, target))
                    source_degree[source] += 1
                    target_degree[target] += 1
        return edges
    raise ValueError("Could not construct a relation graph satisfying the validated degree bounds.")


def generate_rdf(config: GenerationConfig) -> Graph:
    validate_config(config)
    rng = random.Random(config.seed)
    fake = Faker("zh_TW")
    fake.seed_instance(config.seed)
    graph = Graph()
    for prefix, namespace in (("foaf", FOAF), ("aiiso", AIISO), ("ex", EX)):
        graph.bind(prefix, namespace)
    people = [EX[f"person/{index:04d}"] for index in range(1, config.people + 1)]
    students = people[:config.students]
    teachers = people[config.students - config.overlapping_people:]
    courses = [EX[f"course/{index:04d}"] for index in range(1, config.courses + 1)]
    communities = [EX[f"community/{index:04d}"] for index in range(1, config.communities + 1)]
    for person in people:
        graph.add((person, RDF.type, FOAF.Person))
        graph.add((person, FOAF.name, Literal(fake.name(), lang="zh")))
        if person in students:
            graph.add((person, RDF.type, STUDENT))
        if person in teachers:
            graph.add((person, RDF.type, TEACHER))
    for course in courses:
        graph.add((course, RDF.type, AIISO.Course))
        graph.add((course, DIFFICULTY, EX[rng.choice(("初級", "中級", "高級"))]))
    for community in communities:
        graph.add((community, RDF.type, COMMUNITY))
        graph.add((community, COMMUNITY_TYPE, EX[rng.choice(("研究團隊", "興趣社團"))]))
    for subject, entity_kind, predicate in (
        (people, "person", None), (courses, "course", None), (communities, "community", None)):
        for entity in subject:
            for field, choices in OPTIONS.items():
                if not field.startswith(entity_kind):
                    continue
                count = config.attributes[field]
                selected = rng.sample(choices, rng.randint(count.minimum, count.maximum))
                for value in selected:
                    graph.add((entity, PREDICATES[field], EX[f"value/{value}"]))
    relations = ((students, courses, ENROLLED_IN, "enrollment"),
                 (teachers, courses, TEACHES_COURSE, "teaching"),
                 (people, communities, FOAF.member, "membership"))
    for sources, targets, predicate, key in relations:
        for source, target in _relation_edges(sources, targets, config.relations[key], rng):
            if key == "membership":
                graph.add((target, FOAF.member, source))
            else:
                graph.add((source, predicate, target))
    friend_of = URIRef("http://purl.org/vocab/relationship/friendOf")
    for person, friend in friendship_edges(people, config.friends, config.seed):
        graph.add((person, friend_of, friend))
    for person, relative in blood_edges(people, config.blood, config.seed):
        graph.add((person, BLOOD_RELATED_TO, relative))
    assign_course_names(graph, courses)
    assign_community_names(graph, communities)
    validate_generated_names(graph)
    return graph


def serialize_turtle(config: GenerationConfig) -> str:
    """Return Turtle for this config; serialization order is not a stability guarantee."""
    return generate_rdf(config).serialize(format="turtle")
