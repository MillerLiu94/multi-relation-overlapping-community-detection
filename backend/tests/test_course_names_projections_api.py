"""All existing projections use saved names and retain URI identity."""
import pytest
from rdflib import RDF

from app.generation.vocabulary import COMMUNITY, FOAF

from .community_name_helpers import joint_case
from .course_name_helpers import client, create


@pytest.mark.parametrize("joint_case", ["default", "single", "zero"], indirect=True)
def test_saved_names_match_entity_tables_graph_and_inverse_relations(client, joint_case):
    detail, rdf = create(client, joint_case)
    base = f"/api/datasets/{detail['id']}"
    entities = {entity["id"]: entity for entity in detail["entities"]}
    tables = client.get(f"{base}/tables").json()
    assert set(tables) == {"people", "courses", "communities", "enrollment", "teaching", "membership"}
    for table in tables.values():
        for identity in table["row_entities"] + (table["column_entities"] or []):
            assert identity["label"] == entities[identity["uri"]]["label"]
        assert table["rows"] == [identity["label"] for identity in table["row_entities"]]
        if table["column_entities"]:
            assert table["columns"] == [identity["label"] for identity in table["column_entities"]]
    assert len(tables["courses"]["columns"]) == 12
    assert all(column.split(":")[0] in {"field", "difficulty", "teaching_method"}
               for column in tables["courses"]["columns"])
    assert len(tables["communities"]["columns"]) == 12
    assert all(column.split(":")[0] in {"type", "theme", "activity"}
               for column in tables["communities"]["columns"])
    graph = client.get(f"{base}/graph").json()
    assert {node["id"]: node["label"] for node in graph["nodes"]} == {
        uri: entity["label"] for uri, entity in entities.items()}
    for relation in ("enrollment", "teaching", "membership"):
        table = tables[relation]
        expected = {(source["uri"], target["uri"])
                    for row, source in zip(table["values"], table["row_entities"])
                    for value, target in zip(row, table["column_entities"]) if value}
        actual = {(edge["from"], edge["to"]) for edge in graph["edges"] if edge["label"] == relation}
        assert actual == expected
        if relation == "membership":
            assert actual == {(str(person), str(community))
                              for community, person in rdf.subject_objects(FOAF.member)}
    assert all((community, RDF.type, COMMUNITY) in rdf
               for community, _ in rdf.subject_objects(FOAF.member))
    assert client.post(f"{base}/validations").json()["passed"]
    assert client.get(f"{base}/tables").json() == tables
