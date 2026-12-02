"""Community names are readable, unique, and follow recorded themes."""
import pytest
from dataclasses import asdict

from app.generation.config import GenerationConfig

from .community_name_helpers import assert_community_names, joint_case
from .course_name_helpers import assert_course_names, client, create


@pytest.mark.parametrize("payload,count", [({}, 3), ({"communities": 17}, 17)])
def test_generated_community_names_follow_themes_after_reload(client, payload, count):
    detail, _ = create(client, payload)
    assert_community_names(detail, count)


def test_saved_metadata_identifies_both_naming_resources(client):
    detail, _ = create(client)
    assert detail["generator_version"] == "1.5.0"
    assert set(detail["naming_resources"]) == {"courses", "communities"}
    for kind, version in (("courses", "synthetic-course-names-v1"),
                          ("communities", "synthetic-community-names-v2")):
        resource = detail["naming_resources"][kind]
        assert resource["catalog_version"] == version
        assert resource["rule_version"] == "composed-names-v1"
        assert len(resource["sha256"]) == 64
    base = f"/api/datasets/{detail['id']}"
    assert client.get(base).json() == detail
    assert client.get("/api/datasets").json()[0]["naming_resources"] == detail["naming_resources"]


@pytest.mark.parametrize("seed", [42, 7])
@pytest.mark.parametrize("joint_case", ["default", "single", "zero", "multiple"], indirect=True)
def test_joint_300_courses_100_communities_follow_recorded_attributes(client, joint_case, seed):
    detail, rdf = create(client, {**joint_case, "seed": seed})
    assert_course_names(detail, 300)
    communities = assert_community_names(detail, 100)
    count = joint_case.get("attributes", {}).get("community_themes", {}).get("maximum")
    if count == 1:
        assert all(entity["properties"]["主題"] == ["人工智慧"] for entity in communities)
    if count == 6:
        assert all(len(entity["properties"]["主題"]) == 6 for entity in communities)
    if count in (0, 1):
        stem = "人工智慧" if count else "探索交流"
        # The first composed candidate collides with the third catalog name.
        for kind, third, fourth in (("研究團隊", "協作方法研究團隊", "協作方法研究小組"),
                                    ("興趣社團", "協作知識交流社", "協作知識研習會")):
            group = [entity for entity in communities if entity["properties"]["社團類型"] == [kind]]
            assert group[2]["label"] == f"{stem}：{third}"
            assert group[3]["label"] == f"{stem}：{fourth}"
            assert any("：" in entity["label"] for entity in group[3:])
    assert client.post(f"/api/datasets/{detail['id']}/validations").json()["passed"]
    repeated, repeated_rdf = create(client, detail["config"])
    assert repeated["id"] != detail["id"]
    assert repeated["config"] == detail["config"]
    assert repeated["naming_resources"] == detail["naming_resources"]
    assert repeated["entities"] == detail["entities"]
    assert set(rdf) == set(repeated_rdf)


def test_community_count_exceeds_100_and_composition_capacity(client):
    attributes = asdict(GenerationConfig())["attributes"]
    attributes["community_themes"] = {"minimum": 0, "maximum": 0}
    detail, _ = create(client, {"communities": 1001, "attributes": attributes})
    communities = assert_community_names(detail, 1001)
    assert any("與" in entity["label"] for entity in communities)
