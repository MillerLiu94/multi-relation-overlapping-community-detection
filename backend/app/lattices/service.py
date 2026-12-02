"""Build complete concept lattices and atomically save a validated set."""
import json
import os
from datetime import datetime, timezone
from uuid import uuid4

import concepts
from rdflib import Graph

from ..formal_contexts.tables import convert_dataset
from ..validation.history import history, snapshot


def build(table):
    objects = [f'o{i}' for i in range(len(table.rows))]
    attributes = [f'a{i}' for i in range(len(table.columns))]
    context = concepts.Context(objects, attributes, [tuple(bool(v) for v in row) for row in table.values])
    lattice = context.lattice
    return {'concepts': [
        {'id': concept.index,
         'objects': [table.row_entities[int(item[1:])]['uri'] for item in concept.extent],
         'attributes': [table.columns[int(item[1:])] for item in concept.intent],
         'upper': [item.index for item in concept.upper_neighbors],
         'lower': [item.index for item in concept.lower_neighbors]}
        for concept in lattice]}


def create(store, identifier):
    checked = history(store, identifier)
    if not checked['latest'] or not checked['latest']['passed']:
        raise ValueError('目前資料版本必須先通過檢查。')
    version, data, problem = snapshot(store, identifier)
    if problem or version != checked['current_version']:
        raise ValueError('資料已變更，請重新檢查。')
    graph = Graph().parse(data=data, format='turtle')
    tables = convert_dataset(graph)
    lattices = {name: build(tables[name]) for name in ('people', 'courses', 'communities')}
    return save(store, identifier, version, lattices)


def save(store, identifier, version, lattices, result_id=None):
    result = {'id': result_id or uuid4().hex, 'version': version,
              'created_at': datetime.now(timezone.utc).isoformat(), 'lattices': lattices}
    directory = store.directory / 'lattices' / identifier
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (result['id'] + '.json')
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')
    os.replace(temporary, path)
    return result


def latest(store, identifier):
    snapshot(store, identifier)
    from .results import complete
    results = complete(store, identifier)
    return results[0] if results else None
