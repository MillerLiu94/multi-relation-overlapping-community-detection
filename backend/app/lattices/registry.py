"""One queue per dataset store in this backend process."""
from threading import Lock
from .jobs import JobQueue

_queues = {}
_lock = Lock()


def queue_for(store):
    key = str(store.directory.resolve())
    with _lock:
        if key not in _queues:
            _queues[key] = JobQueue(store)
        return _queues[key]
