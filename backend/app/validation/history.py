"""Content-addressed dataset snapshots and validation history."""
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from uuid import uuid4
from rdflib import Graph
from .checks import validate
from .tables import validate_tables


def snapshot(store, identifier):
    if not identifier.isalnum() or not (store.directory / f'{identifier}.json').is_file():
        raise FileNotFoundError(identifier)
    try:
        data = (store.directory / f'{identifier}.ttl').read_bytes()
        problem = None
    except OSError as error:
        data, problem = None, str(error)
    version = hashlib.sha256(data if data is not None else b'\x00unreadable').hexdigest()
    directory = store.directory / 'versions' / identifier
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f'{version}.ttl'
    if data is not None and not path.exists():
        path.write_bytes(data)
        metadata_path = store.directory / f'{identifier}.json'
        try:
            metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError):
            metadata = None
        if isinstance(metadata, dict):
            _save_snapshot_metadata(directory / f'{version}.json', version, metadata)
    return version, data, problem


def _save_snapshot_metadata(path, version, metadata):
    """Keep the first metadata record paired with a content-addressed RDF snapshot."""
    record = {'version': version, 'dataset_metadata': metadata}
    temporary = path.with_name(f'{path.name}.{uuid4().hex}.tmp')
    temporary.write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')
    try:
        os.link(temporary, path)
    except FileExistsError:
        pass
    finally:
        temporary.unlink(missing_ok=True)


def read_snapshot_metadata(store, identifier, version):
    if not identifier.isalnum() or not re.fullmatch(r"[a-f0-9]{64}", version):
        return None
    path = store.directory / "versions" / identifier / f"{version}.json"
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(record, dict) and record.get("version") == version:
        metadata = record.get("dataset_metadata")
        if isinstance(metadata, dict):
            return metadata
    return None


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
    directory = store.directory / 'validations' / identifier
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{result['id']}.json"
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')
    os.replace(temporary, path)
    return result


def history(store, identifier):
    version, _, _ = snapshot(store, identifier)
    directory = store.directory / 'validations' / identifier
    results = [json.loads(path.read_text(encoding='utf-8')) for path in directory.glob('*.json')]
    results.sort(key=lambda item: item['created_at'], reverse=True)
    return {'current_version': version,
            'latest': next((item for item in results if item['version'] == version), None),
            'history': results}
