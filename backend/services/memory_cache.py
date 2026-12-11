"""Cache local cu expirare și protecție la invalidări concurente."""

from collections import OrderedDict
from copy import deepcopy
from threading import RLock
from time import monotonic


class MemoryCache:
    def __init__(self, ttl_seconds=60, max_entries=512, clock=monotonic):
        if ttl_seconds <= 0 or max_entries <= 0:
            raise ValueError('TTL și capacitatea trebuie să fie pozitive.')
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._clock = clock
        self._entries = OrderedDict()
        self._generation = 0
        self._lock = RLock()

    def get_or_load(self, key, loader):
        with self._lock:
            entry = self._entries.get(key)
            if entry and entry[0] > self._clock():
                self._entries.move_to_end(key)
                return deepcopy(entry[1])
            self._entries.pop(key, None)
            generation = self._generation
        value = loader()
        if value is not None:
            with self._lock:
                if generation == self._generation:
                    self._entries[key] = (self._clock() + self.ttl_seconds, deepcopy(value))
                    self._entries.move_to_end(key)
                    while len(self._entries) > self.max_entries:
                        self._entries.popitem(last=False)
        return value

    def get(self, key):
        return self.get_or_load(key, lambda: None)

    def is_set(self, key):
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return False
            if entry[0] <= self._clock():
                self._entries.pop(key, None)
                return False
            return True

    def set(self, key, value):
        if value is None:
            return
        with self._lock:
            self._generation += 1
            self._entries[key] = (self._clock() + self.ttl_seconds, deepcopy(value))
            self._entries.move_to_end(key)
            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)

    def remove(self, key):
        with self._lock:
            self._generation += 1
            self._entries.pop(key, None)

    def remove_by_prefix(self, prefix):
        with self._lock:
            self._generation += 1
            for key in list(self._entries):
                if key.startswith(prefix):
                    del self._entries[key]

    def clear(self):
        with self._lock:
            self._entries.clear()
            self._generation += 1


cache = MemoryCache()
