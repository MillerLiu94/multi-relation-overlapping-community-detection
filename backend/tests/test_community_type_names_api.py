"""Community names describe their recorded type as well as their themes."""
import pytest

from .community_name_helpers import assert_community_names, joint_case
from .course_name_helpers import client, create


def test_research_communities_have_research_team_names_after_reload(client):
    detail, _ = create(client)
    communities = [entity for entity in detail["entities"] if entity["type"] == "community"]
    assert {entity["properties"]["社團類型"][0] for entity in communities} == {"研究團隊"}
    assert all("研究" in entity["label"] for entity in communities)
    assert communities[0]["label"] == "網路安全研究團隊"


@pytest.mark.parametrize("joint_case", ["default", "single", "zero", "multiple"], indirect=True)
def test_both_community_types_have_matching_names_in_all_theme_modes(client, joint_case):
    detail, _ = create(client, {**joint_case, "seed": 44})
    communities = assert_community_names(detail, 100)
    assert {entity["properties"]["社團類型"][0] for entity in communities} == {"研究團隊", "興趣社團"}
    for entity in communities:
        assert entity["properties"]["名稱"] == [entity["label"]]
