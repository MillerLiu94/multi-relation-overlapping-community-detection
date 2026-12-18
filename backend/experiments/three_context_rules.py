"""三類別第 1 輪對照共用的名稱與規則描述。"""
from app.relationship_analysis.multi_context.candidates import (
    CANDIDATE_LABEL, CANDIDATE_RULE, FIXED_POINT_CANDIDATE_LABEL,
)
from app.relationship_analysis.multi_context.comparison_candidates import (
    CANDIDATE_STATUS_LABELS,
)
from app.relationship_analysis.multi_context.round_comparison import (
    COMPARABLE_LABEL,
)
from app.relationship_analysis.multi_context.snapshot import SCALING_RULE


def short(uri):
    return uri.rsplit("/", 1)[-1]


def names(uris):
    return "／".join(short(uri) for uri in uris) if uris else "（空）"


def comparison_rules():
    return {
        "mode": "three_context_rca_round1",
        "categories": ["people", "courses", "communities"],
        "cross_directions": {
            "enrollment": {"forward": "人物→課程", "reverse": "課程→人物"},
            "teaching": {"forward": "人物→課程", "reverse": "課程→人物"},
            "membership": {"forward": "人物→社團", "reverse": "社團→人物"},
        },
        "person_relations": ["R1", "R2", "R3", "R4"],
        "person_direction": "對稱配對展開雙向",
        "scaling": "三類別都讀取第 0 輪概念格快照，同步縮放並各重算一次概念格",
        "aliases": "同類別符合物件完全相同的關係欄合併；別名以關係類型方向、目標類別與目標外延識別",
        "scaling_rule": SCALING_RULE,
        "candidate_rule": CANDIDATE_RULE,
        "candidate_label": CANDIDATE_LABEL,
        "candidate_condition": "內涵至少含一個關係屬性、extent 達最小群規模且小於全體人物",
        "fixed_point_candidate_label": FIXED_POINT_CANDIDATE_LABEL,
        "multi_round_scaling": "每輪同步讀取前一輪三類概念格各重算一次，保留原有欄與累積關係欄，"
                               "相同物件集合的關係欄合併並保留來源別名",
        "fixed_point_rule": "三類概念格的外延與合併欄位後的內涵，以及累積關係欄，"
                            "都與前一輪相同時記為固定點；達輪數上限未收斂記為「未達固定點」",
        "round_comparison": "同一固定輸入下比較第 1 輪「一輪對照候選」與固定點候選；"
                            "按人物 URI 集合辨認新增、消失與成員相同，成員相同時比較"
                            "內涵、來源別名及各別名支持配對；未達固定點時候選差異記為"
                            "「不可比較」並附逐輪診斷",
        "comparison_status_labels": {
            "comparable": COMPARABLE_LABEL, **CANDIDATE_STATUS_LABELS,
        },
        "handoff": "完整判讀交接與稀疏交接皆須完整涵蓋物件兩端；稀疏交接明定未列配對為 0；"
                   "反向僅在同版本同範圍直接轉置時沿用涵蓋判定；"
                   "任一選用方向仍有未知配對時輸出「輸入不完整」並停止候選產生",
    }
