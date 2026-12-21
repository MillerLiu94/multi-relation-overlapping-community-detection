"""Compare saved inference stages as RDF graphs, independent of serialization."""
from rdflib import Graph
from rdflib.compare import isomorphic
from rdflib.util import from_n3


def _graph(stage):
    graph = Graph()
    for row in stage.get("triples", []):
        graph.add(tuple(from_n3(term) for term in row["triple"]))
    return graph


def compare_results(original, replay, source_job_id):
    """Compare the complete RDF graph saved for every stage in both results."""
    original_stages = original.get("stages", {})
    replay_stages = replay.get("stages", {})
    stage_names = sorted(set(original_stages) | set(replay_stages))
    stages = {
        name: name in original_stages and name in replay_stages and
        isomorphic(_graph(original_stages[name]), _graph(replay_stages[name]))
        for name in stage_names
    }
    return {"source_job_id": source_job_id, "equivalent": bool(stages) and all(stages.values()),
            "stages": stages}
