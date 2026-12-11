import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from backend.services.catalog import CatalogPublicService
from backend.services.memory_cache import MemoryCache


class CatalogCacheTests(unittest.TestCase):
    def test_public_catalog_is_cached_as_detached_data_and_can_be_invalidated(self):
        cache = MemoryCache()
        service = CatalogPublicService(Mock(), cache)
        book = SimpleNamespace(id=1, titlu='Titlu', descriere=None, url_imagine_coperta=None,
                               utilizatori=SimpleNamespace(nume_utilizator='Autor'), categorii=[])
        service.get_carti_publicate = Mock(return_value=[book])
        self.assertEqual(service.get_catalog_snapshot()[0]['titlu'], 'Titlu')
        book.titlu = 'Titlu nou'
        self.assertEqual(service.get_catalog_snapshot()[0]['titlu'], 'Titlu')
        service.get_carti_publicate.assert_called_once()
        cache.clear()
        self.assertEqual(service.get_catalog_snapshot()[0]['titlu'], 'Titlu nou')
