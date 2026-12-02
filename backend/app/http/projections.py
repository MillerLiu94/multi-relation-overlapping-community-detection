"""Read-friendly dataset entity and graph projections for the web client."""
from rdflib import Graph, URIRef
from rdflib.namespace import RDF

from ..generation.vocabulary import (ACTIVITY, AIISO, COMMUNITY, COMMUNITY_TYPE,
                                    BIOLOGICAL_PARENT_OF, BIOLOGICAL_SIBLING_OF,
                                    BLOOD_RELATED_TO, DIFFICULTY, ENROLLED_IN, EX,
                                    EXPERTISE, FIELD, FOAF, INTEREST, STUDENT,
                                    TEACHER, TEACHES_COURSE, TEACHING_METHOD, THEME)
from ..ontology.shared_participation import person_relationships

TYPES = {FOAF.Person: "person", AIISO.Course: "course", COMMUNITY: "community"}
RELATIONS = {ENROLLED_IN: "enrollment", TEACHES_COURSE: "teaching",
             FOAF.member: "membership"}
PERSON_RELATION_KINDS = {
    str(EX.sharedCourseWith): "shared-course",
    str(EX.sharedCommunityWith): "shared-community",
    "http://purl.org/vocab/relationship/friendOf": "friend",
    str(BLOOD_RELATED_TO): "blood",
    str(BIOLOGICAL_SIBLING_OF): "blood",
    str(BIOLOGICAL_PARENT_OF): "blood",
}
PROPERTIES = {RDF.type: "身分", FOAF.name: "名稱", INTEREST: "興趣",
              EXPERTISE: "專長", FIELD: "領域", DIFFICULTY: "難度",
              TEACHING_METHOD: "教學型態", COMMUNITY_TYPE: "社團類型",
              THEME: "主題", ACTIVITY: "活動特徵"}


def _label(graph: Graph, entity: URIRef) -> str:
    return str(graph.value(entity, FOAF.name) or str(entity).rsplit("/", 1)[-1])


def _value(value: URIRef) -> str:
    raw = str(value)
    return raw.rsplit("/", 1)[-1] if "/value/" in raw else raw.rsplit("/", 1)[-1]


def dataset_entities(graph: Graph) -> list[dict]:
    entities = []
    for rdf_type, kind in TYPES.items():
        for uri in sorted(graph.subjects(RDF.type, rdf_type), key=str):
            properties = {}
            for predicate, label in PROPERTIES.items():
                values = sorted({_value(v) for v in graph.objects(uri, predicate)})
                if values:
                    properties[label] = values
            entities.append({"id": str(uri), "label": _label(graph, uri),
                             "type": kind, "properties": properties})
    return entities


def _edge(source, target, label, category, directed=True, relation_id=None):
    source, target = str(source), str(target)
    if not directed and target < source:
        source, target = target, source
    edge = {"id": f"{category}:{relation_id or category}:{source}:{target}", "from": source,
            "to": target, "label": label, "category": category}
    if directed:
        edge["arrows"] = "to"
    return edge


def dataset_graph(graph: Graph, metadata: dict | None = None) -> dict:
    entities = dataset_entities(graph)
    nodes = [{"id": entity["id"], "label": entity["label"],
              "group": entity["type"], "title": entity["label"]}
             for entity in entities]
    edges = []
    for predicate, category in RELATIONS.items():
        for source, target in graph.subject_objects(predicate):
            if predicate == FOAF.member:
                source, target = target, source
            edges.append(_edge(source, target, category, category))
    relationships = person_relationships(graph, metadata or {})
    for relation in relationships["relationships"]:
        category = PERSON_RELATION_KINDS.get(relation["type"]["id"])
        if category:
            first, second = (person["id"] for person in relation["people"])
            edges.append(_edge(first, second, relation["type"]["label"], category,
                               relation.get("direction") == "directed",
                               relation["type"]["id"]))
    return {"nodes": nodes, "edges": edges,
            "generation_status": relationships["generation_status"]}
