"""多輪引擎測試共用的快照、fixture、匯入路徑與概念格輔助。"""
import hashlib
import sys
from pathlib import Path

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))
from app.relationship_analysis.multi_context import (
    build_snapshot, run_first_round, run_rounds,
)
from app.relationship_analysis.multi_context.round_contexts import (
    columns_signature, lattice_signature,
)
from three_context_cases import (
    SELECTION_FULL, SELECTION_NO_MEMBERSHIP, build_graph, build_handoff,
)
from two_category_cases import (
    SELECTION_TWO_CATEGORY, build_two_category_graph,
    build_two_category_handoff,
)


def short(uri):
    return uri.rsplit("/", 1)[-1]


def names(uris):
    return tuple(sorted(short(uri) for uri in uris))


def snapshot(graph, dataset_id):
    data = graph.serialize(format="turtle").encode("utf-8")
    return build_snapshot(graph, dataset_id, hashlib.sha256(data).hexdigest())


def has_extent(lattice, extent):
    expected = tuple(sorted(extent))
    return any(names(concept["objects"]) == expected
               for concept in lattice["concepts"])


@pytest.fixture(scope="module")
def three():
    snap = snapshot(build_graph(), "threeContextRca")
    return snap, build_handoff(snap["objects"], "sparse")


@pytest.fixture(scope="module")
def two():
    snap = snapshot(build_two_category_graph(), "twoCategoryRca")
    return snap, build_two_category_handoff(snap["objects"])
