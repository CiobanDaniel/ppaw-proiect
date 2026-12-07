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

    def test_explicit_operations_and_prefix_removal(self):
        now = [0]
        cache = MemoryCache(ttl_seconds=10, clock=lambda: now[0])
        cache.set('book:1', {'title': 'A'})
        cache.set('book:2', {'title': 'B'})
        cache.set('category:1', 'C')
        self.assertTrue(cache.is_set('book:1'))
        self.assertEqual(cache.get('book:1'), {'title': 'A'})
        cache.remove('book:2')
        cache.remove_by_prefix('book:')
        self.assertIsNone(cache.get('book:1'))
        self.assertEqual(cache.get('category:1'), 'C')
        now[0] = 10
        self.assertFalse(cache.is_set('category:1'))
