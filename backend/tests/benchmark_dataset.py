"""Report generation and read-projection costs for a few-thousand-entity dataset."""
import json
from time import perf_counter

from app.generation.config import GenerationConfig
from app.generation.generator import generate_rdf
from app.formal_contexts.tables import convert_dataset
from app.http.projections import dataset_entities, dataset_graph


def main():
    config = GenerationConfig(students=1600, teachers=400, overlapping_people=100,
                              courses=300, communities=100, seed=42)
    started = perf_counter()
    graph = generate_rdf(config)
    generated = perf_counter()
    tables = convert_dataset(graph)
    converted = perf_counter()
    entities = dataset_entities(graph)
    projected = perf_counter()
    graph_data = dataset_graph(graph)
    graphed = perf_counter()
    print(json.dumps({
        "triple_count": len(graph), "entity_count": len(entities),
        "graph_nodes": len(graph_data["nodes"]), "graph_edges": len(graph_data["edges"]),
        "table_shapes": {key: [len(value.rows), len(value.columns)]
                         for key, value in tables.items()},
        "seconds": {"generate": round(generated - started, 3),
                    "tables": round(converted - generated, 3),
                    "entity_projection": round(projected - converted, 3),
                    "graph_projection": round(graphed - projected, 3)},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
