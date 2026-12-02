"""Find complete, successfully saved lattice results."""
import json


def complete(store, identifier):
    results = []
    for path in (store.directory / 'lattices' / identifier).glob('*.json'):
        try:
            result = json.loads(path.read_text(encoding='utf-8'))
            lattices = result['lattices']
            if set(lattices) != {'people', 'courses', 'communities'}:
                continue
            if not all(isinstance(lattices[n]['concepts'], list) and lattices[n]['concepts'] and
                       all(all(k in c for k in ('id', 'objects', 'attributes', 'upper', 'lower'))
                           for c in lattices[n]['concepts']) for n in lattices):
                continue
            job_path = store.directory / 'jobs' / path.name
            if job_path.exists():
                job = json.loads(job_path.read_text(encoding='utf-8'))
                if job['status'] != 'completed' or job.get('result_id') != result['id']:
                    continue
            if all(result.get(k) for k in ('id', 'version', 'created_at')):
                results.append(result)
        except (ValueError, KeyError, TypeError, OSError, AttributeError):
            continue
    return sorted(results, key=lambda item: item['created_at'], reverse=True)
