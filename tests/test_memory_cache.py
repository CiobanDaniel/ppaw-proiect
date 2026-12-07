import unittest

from backend.services.memory_cache import MemoryCache


class MemoryCacheTests(unittest.TestCase):
    def test_hit_copy_expiry_and_capacity(self):
        now = [0]
        cache = MemoryCache(ttl_seconds=10, max_entries=1, clock=lambda: now[0])
        calls = []
        def load():
            calls.append(1)
            return [{'name': 'original'}]
        cache.get_or_load('a', load)[0]['name'] = 'changed'
        self.assertEqual(cache.get_or_load('a', load)[0]['name'], 'original')
        self.assertEqual(len(calls), 1)
        now[0] = 10
        cache.get_or_load('a', load)
        cache.get_or_load('b', load)
        cache.get_or_load('a', load)
        self.assertEqual(len(calls), 4)

    def test_invalidation_during_load_does_not_cache_stale_value(self):
        cache = MemoryCache()
        def stale_load():
            cache.clear()
            return 'stale'
        self.assertEqual(cache.get_or_load('a', stale_load), 'stale')
        self.assertEqual(cache.get_or_load('a', lambda: 'fresh'), 'fresh')

    def test_none_is_not_cached(self):
        cache = MemoryCache()
        self.assertIsNone(cache.get_or_load('missing', lambda: None))
        self.assertEqual(cache.get_or_load('missing', lambda: 'found'), 'found')
