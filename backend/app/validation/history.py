"""Validate a dataset snapshot and retrieve previous validation results."""
from datetime import datetime, timezone
from uuid import uuid4

from rdflib import Graph

from ..datasets.snapshots import snapshot
from .checks import validate
from .tables import validate_tables


def run(store, identifier):
    version, data, problem = snapshot(store, identifier)
    issues, incomplete = [], []
    try:
        if problem is not None:
            raise ValueError(problem)
        graph = Graph().parse(data=data, format='turtle')
    except Exception as error:
        issues.append({'severity': 'error', 'code': 'unreadable', 'message': str(error)})
        incomplete = ['物件類型', '關係端點與身分', '屬性與允許值', '六張二元表']
    else:
        issues = validate(graph)
        table_issues, incomplete = validate_tables(graph)
        issues.extend(table_issues)
    result = {'id': uuid4().hex, 'version': version,
              'created_at': datetime.now(timezone.utc).isoformat(),
              'issues': issues, 'incomplete': incomplete,
              'passed': not incomplete and not any(i['severity'] == 'error' for i in issues)}
    store.collection('validations', identifier).write_json(f"{result['id']}.json", result)
    return result


def history(store, identifier):
    version, _, _ = snapshot(store, identifier)
    collection = store.collection('validations', identifier)
    results = [collection.read_json(f"{name}.json") for name in collection.names('*.json')]
    results.sort(key=lambda item: item['created_at'], reverse=True)
    return {'current_version': version,
            'latest': next((item for item in results if item['version'] == version), None),
            'history': results}
