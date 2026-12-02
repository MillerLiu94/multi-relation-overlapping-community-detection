"""Project explicit symmetric facts as unique undirected relationships."""
from ..generation.vocabulary import FOAF


def undirected_relationships(graph, people, predicate, label, category, category_label):
    pairs = set()
    for first, second in graph.subject_objects(predicate):
        if first in people and second in people and first != second:
            pairs.add(tuple(sorted((first, second), key=str)))

    def identity(person):
        return {"id": str(person), "label": str(graph.value(person, FOAF.name) or person)}

    return [{
        "people": [identity(person) for person in pair],
        "type": {"id": str(predicate), "label": label},
        "category": {"id": str(category), "label": category_label},
        "evidence": [],
    } for pair in sorted(pairs, key=lambda pair: tuple(map(str, pair)))]
