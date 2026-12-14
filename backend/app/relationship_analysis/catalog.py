"""Fixed analysis levels and their RDF evidence predicates."""
from ..generation.vocabulary import (
    BIOLOGICAL_PARENT_OF, BIOLOGICAL_SIBLING_OF, BLOOD_RELATED_TO, EX,
)
from ..ontology.friends import FRIEND_OF
from ..ontology.kinship import SIBLING_LABEL

STRATEGY_VERSION = "fixed-r1-r4-v1"
ANALYSIS_STRATEGIES = {STRATEGY_VERSION: ("R1", "R2", "R3", "R4")}
RELATION_TYPES = {
    "R1": ("共同修課", EX.sharedCourseWith),
    "R2": ("共同社團", EX.sharedCommunityWith),
    "R3": ("好友", FRIEND_OF),
    "R4": ("血緣", BLOOD_RELATED_TO),
}
SHARED_TYPES = {str(predicate): kind for kind, (_, predicate) in RELATION_TYPES.items()
                if kind in ("R1", "R2")}
ASSERTED_TYPES = {
    FRIEND_OF: "R3",
    BLOOD_RELATED_TO: "R4",
    BIOLOGICAL_SIBLING_OF: "R4",
    BIOLOGICAL_PARENT_OF: "R4",
}
PREDICATE_LABELS = {
    FRIEND_OF: "好友",
    BLOOD_RELATED_TO: "血緣",
    BIOLOGICAL_SIBLING_OF: SIBLING_LABEL,
    BIOLOGICAL_PARENT_OF: "生物學父母",
}
