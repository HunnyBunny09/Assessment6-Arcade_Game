"""A tiny in-process stand-in for the parts of Redis the gateway uses (Player build only).

Used when REDIS_URL starts with "memory://". It lives in one process, so counters are lost when the arcade is closed
and are not shared between workers. That is fine for one player on one computer. The Developer build uses real Redis.
"""
import threading
import time


class MemoryRedis:
    def __init__(self):
        self._lock = threading.RLock()
        self._zsets = {}  # key -> {member: score}
        self._numbers = {}  # key -> int
        self._expires = {}  # key -> unix time

    # --- housekeeping -------------------------------------------------
    def _alive(self, key):
        """Drop the key if its time is up. Call with the lock held."""
        at = self._expires.get(key)
        if at is not None and at <= time.time():
            self._zsets.pop(key, None)
            self._numbers.pop(key, None)
            self._expires.pop(key, None)

    def flushdb(self):
        with self._lock:
            self._zsets.clear()
            self._numbers.clear()
            self._expires.clear()
        return True

    # --- the commands the gateway uses --------------------------------
    def zremrangebyscore(self, key, low, high):
        with self._lock:
            self._alive(key)
            members = self._zsets.get(key, {})
            gone = [m for m, s in members.items() if low <= s <= high]
            for member in gone:
                del members[member]
            return len(gone)

    def zadd(self, key, mapping):
        with self._lock:
            self._alive(key)
            members = self._zsets.setdefault(key, {})
            added = sum(1 for m in mapping if m not in members)
            members.update(mapping)
            return added

    def zcard(self, key):
        with self._lock:
            self._alive(key)
            return len(self._zsets.get(key, {}))

    def zrange(self, key, start, end, withscores=False):
        with self._lock:
            self._alive(key)
            ordered = sorted(self._zsets.get(key, {}).items(), key=lambda item: (item[1], item[0]))
            stop = None if end == -1 else end + 1
            chosen = ordered[start:stop]
            return chosen if withscores else [m for m, _ in chosen]

    def zrem(self, key, *members):
        with self._lock:
            self._alive(key)
            entries = self._zsets.get(key, {})
            return sum(1 for m in members if entries.pop(m, None) is not None)

    def incr(self, key):
        with self._lock:
            self._alive(key)
            self._numbers[key] = self._numbers.get(key, 0) + 1
            return self._numbers[key]

    def expire(self, key, seconds):
        with self._lock:
            self._alive(key)
            if key in self._zsets or key in self._numbers:
                self._expires[key] = time.time() + seconds
                return True
            return False

    def delete(self, *keys):
        with self._lock:
            removed = 0
            for key in keys:
                existed = key in self._zsets or key in self._numbers
                self._zsets.pop(key, None)
                self._numbers.pop(key, None)
                self._expires.pop(key, None)
                removed += 1 if existed else 0
            return removed

    def pipeline(self):
        return _Pipeline(self)


class _Pipeline:
    """Collects commands and runs them together, like a Redis pipeline."""

    def __init__(self, store):
        self._store = store
        self._queue = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def __getattr__(self, name):
        command = getattr(self._store, name)

        def queue(*args, **kwargs):
            self._queue.append((command, args, kwargs))
            return self

        return queue

    def execute(self):
        with self._store._lock:
            results = [command(*args, **kwargs) for command, args, kwargs in self._queue]
        self._queue = []
        return results
