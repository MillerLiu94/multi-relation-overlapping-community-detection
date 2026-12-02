"""Attribute count contracts through dataset creation, reload, and table APIs."""
import pytest
from fastapi.testclient import TestClient

from app.http import routes
from app.main import app


FIELDS = {
    "person_interests": ("person", "興趣", "people", "interest",
                         ("人工智慧", "資料科學", "網路安全", "音樂", "攝影", "運動")),
    "person_expertise": ("person", "專長", "people", "expertise",
                         ("人工智慧", "資料科學", "網路安全", "程式設計", "數學")),
    "course_fields": ("course", "領域", "courses", "field",
                      ("人工智慧", "資料科學", "網路安全", "程式設計", "數學", "音樂")),
    "course_methods": ("course", "教學型態", "courses", "teaching_method",
                       ("講授", "實作", "討論")),
    "community_themes": ("community", "主題", "communities", "theme",
                         ("人工智慧", "資料科學", "網路安全", "音樂", "攝影", "運動")),
    "community_activities": ("community", "活動特徵", "communities", "activity",
                             ("研究", "工作坊", "讀書會", "交流活動")),
}
DEFAULTS = {
    "person_interests": {"minimum": 1, "maximum": 3},
    "person_expertise": {"minimum": 1, "maximum": 2},
    "course_fields": {"minimum": 1, "maximum": 2},
    "course_methods": {"minimum": 1, "maximum": 2},
    "community_themes": {"minimum": 1, "maximum": 2},
    "community_activities": {"minimum": 1, "maximum": 2},
}


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(routes, "store", routes.DatasetStore(tmp_path))
    with TestClient(app) as api:
        yield api


def create_and_reload(client, attributes=None):
    payload = {"students": 3, "teachers": 2, "overlapping_people": 1,
               "courses": 3, "communities": 2, "seed": 41}
    if attributes is not None:
        payload["attributes"] = attributes
    response = client.post("/api/datasets", json=payload)
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["id"] in {item["id"] for item in client.get("/api/datasets").json()}
    reloaded = client.get(f"/api/datasets/{created['id']}")
    assert reloaded.status_code == 200
    detail = reloaded.json()
    assert detail["config"] == created["config"]
    assert detail["config"]["attributes"] == (DEFAULTS if attributes is None else attributes)
    assert len(detail["entities"]) == 9
    return detail


def assert_attribute_counts(detail, attributes):
    for field, (kind, label, _, _, choices) in FIELDS.items():
        for entity in detail["entities"]:
            if entity["type"] != kind:
                continue
            values = entity["properties"].get(label, [])
            assert attributes[field]["minimum"] <= len(values) <= attributes[field]["maximum"]
            assert len(values) == len(set(values))
            assert set(values) <= set(choices)
            if len(values) == len(choices):
                assert set(values) == set(choices)
    for entity in detail["entities"]:
        if entity["type"] == "course":
            assert len(entity["properties"]["難度"]) == 1
        elif entity["type"] == "community":
            assert len(entity["properties"]["社團類型"]) == 1


def test_default_attribute_ranges_are_preserved(client):
    assert_attribute_counts(create_and_reload(client), DEFAULTS)


@pytest.mark.parametrize("field", FIELDS)
def test_each_attribute_can_be_zero_without_changing_other_ranges(client, field):
    attributes = {**DEFAULTS, field: {"minimum": 0, "maximum": 0}}
    assert_attribute_counts(create_and_reload(client, attributes), attributes)


@pytest.mark.parametrize("mode", ["zero", "capacity", "full_range", "ordinary"])
def test_all_attributes_accept_independent_valid_ranges(client, mode):
    attributes = {}
    for field, (_, _, _, _, choices) in FIELDS.items():
        low, high = {"zero": (0, 0), "capacity": (len(choices), len(choices)),
                     "full_range": (0, len(choices)), "ordinary": (1, len(choices) - 1)}[mode]
        attributes[field] = {"minimum": low, "maximum": high}
    assert_attribute_counts(create_and_reload(client, attributes), attributes)


@pytest.mark.parametrize("field", FIELDS)
@pytest.mark.parametrize("invalid", ["negative_minimum", "negative_maximum", "reversed", "capacity"])
def test_api_rejects_invalid_ranges_with_field_and_reason_without_saving(client, field, invalid):
    capacity = len(FIELDS[field][4])
    low, high = {"negative_minimum": (-1, 1), "negative_maximum": (0, -1),
                 "reversed": (2, 1), "capacity": (0, capacity + 1)}[invalid]
    response = client.post("/api/datasets", json={
        "attributes": {**DEFAULTS, field: {"minimum": low, "maximum": high}},
    })
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert field in str(detail)
    if isinstance(detail, list):
        assert all(error["msg"] and error["loc"][-1] in {"minimum", "maximum"} for error in detail)
    else:
        assert ("minimum <= maximum" if invalid == "reversed" else "distinct options") in detail
    assert client.get("/api/datasets").json() == []


def test_zero_attributes_keep_six_tables_candidate_columns_uris_and_relations(client):
    attributes = {field: {"minimum": 0, "maximum": 0} for field in FIELDS}
    detail = create_and_reload(client, attributes)
    identifier = detail["id"]
    tables = client.get(f"/api/datasets/{identifier}/tables").json()
    assert set(tables) == {"people", "courses", "communities", "enrollment", "teaching", "membership"}
    entities = {entity["id"]: entity for entity in detail["entities"]}
    for table, count in (("people", 13), ("courses", 12), ("communities", 12)):
        assert len(tables[table]["columns"]) == count
        for identity in tables[table]["row_entities"]:
            assert identity["uri"] in entities
            assert identity["label"] == entities[identity["uri"]]["label"]
    for _, (kind, label, table, prefix, choices) in FIELDS.items():
        data = tables[table]
        for value in choices:
            column = data["columns"].index(f"{prefix}:{value}")
            assert all(row[column] == 0 for row in data["values"])
        assert all(label not in entity["properties"] for entity in entities.values() if entity["type"] == kind)
    people = [entity for entity in entities.values() if entity["type"] == "person"]
    assert sum("Student" in person["properties"]["身分"] for person in people) == 3
    assert sum("Teacher" in person["properties"]["身分"] for person in people) == 2
    assert sum({"Student", "Teacher"} <= set(person["properties"]["身分"]) for person in people) == 1
    graph = client.get(f"/api/datasets/{identifier}/graph").json()
    for relation, target_kind, role in (("enrollment", "course", "Student"),
                                        ("teaching", "course", "Teacher"),
                                        ("membership", "community", None)):
        pairs = {(edge["from"], edge["to"]) for edge in graph["edges"] if edge["label"] == relation}
        for source, target in pairs:
            assert entities[source]["type"] == "person"
            assert entities[target]["type"] == target_kind
            if role:
                assert role in entities[source]["properties"]["身分"]
        data = tables[relation]
        assert {identity["uri"] for identity in data["row_entities"]} == {person["id"] for person in people}
        assert {identity["uri"] for identity in data["column_entities"]} == {
            uri for uri, entity in entities.items() if entity["type"] == target_kind}
        for row, source in zip(data["values"], data["row_entities"]):
            for value, target in zip(row, data["column_entities"]):
                assert value == int((source["uri"], target["uri"]) in pairs)
