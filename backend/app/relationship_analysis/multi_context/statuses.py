"""三類別多輪結果與輪次對照的共用狀態及標籤。"""
FIXED_POINT = "fixed_point"
LIMIT_REACHED = "limit_reached"
INPUT_INCOMPLETE = "input_incomplete"
COMPLETE = "complete"
COMPARABLE = "comparable"
NOT_COMPARABLE = "not_comparable"
CHANGED = "changed"
UNCHANGED = "unchanged"
COMPARABLE_LABEL = "可比較"
NOT_COMPARABLE_LABEL = "不可比較"
FIXED_POINT_LABEL = "已達固定點"
LIMIT_LABEL = "未達固定點"
CANDIDATE_STATUS_LABELS = {
    CHANGED: "有差異",
    UNCHANGED: "無差異",
    NOT_COMPARABLE: NOT_COMPARABLE_LABEL,
}
