"""Thread-local runtime bookkeeping for background inference jobs."""
from threading import RLock


class InferenceRuntime:
    def __init__(self):
        self.lock = RLock()
        self.active = set()
        self.futures = {}
        self.cancellations = {}

    def cleanup(self, key):
        with self.lock:
            self.active.discard(key)
            self.futures.pop(key, None)
            self.cancellations.pop(key, None)
