"""三類別多輪研究案例的共用鍵、標籤與設定。"""
from three_context_cases import SELECTION_FULL, SELECTION_NO_MEMBERSHIP
from two_category_cases import SELECTION_TWO_CATEGORY

TWO_CATEGORY_CASE = "twoCategoryConvergence"
FIXED_POINT_CASE = "threeContextFixedPoint"
LIMIT_FOUR_CASE = "threeContextLimitFour"
MEMBERSHIP_OFF_ROUNDS_CASE = "threeContextMembershipOffRounds"
SAME_MEMBERS_CASE = "threeContextSameMembers"

ROUND_CASE_SPECS = (
    {"key": TWO_CATEGORY_CASE, "label": "兩類別收斂案例（選課雙向）",
     "kind": "two", "max_rounds": 4, "selection": SELECTION_TWO_CATEGORY},
    {"key": FIXED_POINT_CASE, "label": "三類別收斂案例（輪數上限 5）",
     "kind": "three", "max_rounds": 5, "selection": SELECTION_FULL},
    {"key": LIMIT_FOUR_CASE,
     "label": "三類別案例（輪數上限 4，未達固定點）",
     "kind": "three", "max_rounds": 4, "selection": SELECTION_FULL},
    {"key": MEMBERSHIP_OFF_ROUNDS_CASE,
     "label": "三類別案例（關閉社團成員兩方向，多輪）",
     "kind": "three", "max_rounds": 5, "selection": SELECTION_NO_MEMBERSHIP},
    {"key": SAME_MEMBERS_CASE,
     "label": "三類別案例（成員相同但新增來源別名）",
     "kind": "same_members", "max_rounds": 5, "selection": SELECTION_FULL},
)
