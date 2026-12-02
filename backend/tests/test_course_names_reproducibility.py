"""Naming preserves RNG results and RDF semantics across saves and processes."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest
from rdflib import Graph, RDF, URIRef

from app.generation.config import config_from_mapping
from app.generation.generator import generate_rdf
from app.generation.vocabulary import AIISO, BLOOD_RELATED_TO, COMMUNITY, FOAF

from .community_name_helpers import joint_case
from .course_name_helpers import client, create


@pytest.mark.parametrize("payload,expected", [
    ({}, "e4d9aed353272999c4d5fc1c29fec431759af8e33ef439a0e38e8bd27d15c18a"),
    ({"seed": 7}, "1750757c40a506d184c59a08a73c8299647517693301dee02da52cab8818e2f8"),
    ({"courses": 300, "communities": 100},
     "66b6d32c3fe919db6fe1d8e036ad0e1ab972d86643414c3a7a8dbd8bd41d29f7"),
])
def test_naming_preserves_version_1_2_0_people_attributes_roles_and_relations(client, payload, expected):
    _, graph = create(client, payload)
    renamed = set(graph.subjects(RDF.type, AIISO.Course)) | set(graph.subjects(RDF.type, COMMUNITY))
    # Keep the known-answer baseline independent of generated relationships.
    triples = sorted(" ".join(term.n3() for term in triple) for triple in graph
                     if triple[1] != URIRef('http://purl.org/vocab/relationship/friendOf')
                     and triple[1] != BLOOD_RELATED_TO
                     and not (triple[0] in renamed and triple[1] == FOAF.name))
    assert hashlib.sha256("\n".join(triples).encode("utf-8")).hexdigest() == expected


@pytest.mark.parametrize("seed", [42, 7])
@pytest.mark.parametrize("joint_case", ["default", "zero"], indirect=True)
def test_independent_generation_and_reload_preserve_all_rdf_semantics(client, seed, joint_case):
    first, saved = create(client, {**joint_case, "seed": seed})
    second, reloaded = create(client, first["config"])
    assert first["id"] != second["id"]
    assert first["config"] == second["config"]
    assert first["naming_resources"] == second["naming_resources"]
    assert first["entities"] == second["entities"]
    assert set(saved) == set(reloaded)
    assert set(generate_rdf(config_from_mapping(first["config"]))) == set(saved)
    code = (
        "import json,sys; from app.generation.config import config_from_mapping; "
        "from app.generation.generator import generate_rdf; "
        "print(generate_rdf(config_from_mapping(json.loads(sys.argv[1]))).serialize(format='nt'))"
    )
    for hash_seed in ("1", "99"):
        result = subprocess.run(
            [sys.executable, "-c", code, json.dumps(first["config"])],
            cwd=Path(__file__).resolve().parents[1], check=True, capture_output=True,
            text=True, encoding="utf-8",
            env={**os.environ, "PYTHONHASHSEED": hash_seed, "PYTHONIOENCODING": "utf-8"},
        )
        assert set(Graph().parse(data=result.stdout, format="nt")) == set(saved)
