"""Convert RDF datasets to three formal contexts and three binary relations."""
from dataclasses import dataclass

from rdflib import Graph, URIRef
from rdflib.namespace import RDF

from ..generation.vocabulary import (ACTIVITY, AIISO, COMMUNITY, COMMUNITY_TYPE,
                                     DIFFICULTY, ENROLLED_IN, EX, EXPERTISE, FIELD,
                                     FOAF, INTEREST, OPTIONS, STUDENT, TEACHER,
                                     TEACHES_COURSE, TEACHING_METHOD, THEME)


@dataclass(frozen=True)
class BinaryTable:
    """Labeled binary matrix; columns are attributes or related entity labels."""
    rows: list[str]
    columns: list[str]
    values: list[list[int]]
    row_entities: list[dict]
    column_entities: list[dict] | None = None

    def to_dict(self) -> dict:
        return {"rows": self.rows, "columns": self.columns, "values": self.values,
                "row_entities": self.row_entities, "column_entities": self.column_entities}


def _entities(graph: Graph, rdf_type: URIRef) -> list[URIRef]:
    return sorted(graph.subjects(RDF.type, rdf_type), key=str)


def _label(graph: Graph, entity: URIRef, label_graph: Graph | None = None) -> str:
    source = label_graph if label_graph is not None else graph
    value = source.value(entity, FOAF.name)
    return str(value) if value is not None else str(entity)


def _identities(graph: Graph, entities: list[URIRef],
                label_graph: Graph | None = None) -> list[dict]:
    return [{"uri": str(entity), "label": _label(graph, entity, label_graph)}
            for entity in entities]


def _attribute_table(graph: Graph, entities: list[URIRef],
                     specs: list[tuple[str, URIRef, list[URIRef]]],
                     label_graph: Graph | None = None) -> BinaryTable:
    # Keep the full vocabulary, including absent attributes, for stable schemas.
    columns = [name for name, _, values in specs for value in values]
    matrix = [[int((entity, predicate, value) in graph)
               for _, predicate, values in specs for value in values]
              for entity in entities]
    return BinaryTable([_label(graph, entity, label_graph) for entity in entities],
                       columns, matrix, _identities(graph, entities, label_graph))


def attribute_values(field: str) -> list[URIRef]:
    if field == "person_roles":
        return [STUDENT, TEACHER]
    if field == "course_difficulty":
        return [EX[value] for value in ("初級", "中級", "高級")]
    if field == "community_type":
        return [EX[value] for value in ("研究團隊", "興趣社團")]
    option_key = {"interests": "person_interests", "expertise": "person_expertise",
                  "fields": "course_fields", "methods": "course_methods",
                  "themes": "community_themes", "activities": "community_activities"}[field]
    return [EX[f"value/{value}"] for value in OPTIONS[option_key]]


def _context(graph: Graph, kind: str, entities: list[URIRef],
             label_graph: Graph | None = None) -> BinaryTable:
    if kind == "person":
        specs = [("role", RDF.type, attribute_values("person_roles")),
                 ("interest", INTEREST, attribute_values("interests")),
                 ("expertise", EXPERTISE, attribute_values("expertise"))]
    elif kind == "course":
        specs = [("field", FIELD, attribute_values("fields")),
                 ("difficulty", DIFFICULTY, attribute_values("course_difficulty")),
                 ("teaching_method", TEACHING_METHOD, attribute_values("methods"))]
    else:
        specs = [("type", COMMUNITY_TYPE, attribute_values("community_type")),
                 ("theme", THEME, attribute_values("themes")),
                 ("activity", ACTIVITY, attribute_values("activities"))]
    named_specs = [(f"{prefix}:{value.rsplit('/', 1)[-1]}", predicate, [value])
                   for prefix, predicate, values in specs for value in values]
    return _attribute_table(graph, entities, named_specs, label_graph)


def _relation(graph: Graph, sources: list[URIRef], targets: list[URIRef],
              predicate: URIRef, reverse: bool = False,
              label_graph: Graph | None = None) -> BinaryTable:
    rows = [_label(graph, item, label_graph) for item in sources]
    columns = [_label(graph, item, label_graph) for item in targets]
    pairs = set(graph.subject_objects(predicate))
    values = [[int(((target, source) if reverse else (source, target)) in pairs)
               for target in targets] for source in sources]
    return BinaryTable(rows, columns, values, _identities(graph, sources, label_graph),
                       _identities(graph, targets, label_graph))


def convert_dataset(graph: Graph) -> dict[str, BinaryTable]:
    people = _entities(graph, FOAF.Person)
    courses = _entities(graph, AIISO.Course)
    communities = _entities(graph, COMMUNITY)
    return {
        "people": _context(graph, "person", people),
        "courses": _context(graph, "course", courses),
        "communities": _context(graph, "community", communities),
        "enrollment": _relation(graph, people, courses, ENROLLED_IN),
        "teaching": _relation(graph, people, courses, TEACHES_COURSE),
        "membership": _relation(graph, people, communities, FOAF.member, reverse=True),
    }
