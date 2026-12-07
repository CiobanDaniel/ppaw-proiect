import unittest
from unittest.mock import Mock

from sqlalchemy import create_engine

from backend.services.categories import CategoryService, CategoryValidationError
from backend.services.memory_cache import MemoryCache, cache
from backend.crud import SessionLocal


class FakeCategoryRepository:
    def __init__(self):
        self.created = []

    def get_toate_categoriile(self):
        return self.created

    def get_categorie_by_id(self, category_id):
        return next((category for category in self.created if category['id'] == category_id), None)

    def add_categorie(self, name, description):
        category = {'id': len(self.created) + 1, 'nume': name, 'descriere': description}
        self.created.append(category)
        return category

    def update_categorie(self, category_id, name, description):
        category = self.get_categorie_by_id(category_id)
        if category:
            category.update(nume=name, descriere=description)
        return category

    def hard_delete(self, category_id):
        category = self.get_categorie_by_id(category_id)
        if category:
            self.created.remove(category)
        return category


class CategoryServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = CategoryService(FakeCategoryRepository())

    def test_create_normalizes_name(self):
        category = self.service.create('  Ficțiune  ', 'Romane')
        self.assertEqual(category['nume'], 'Ficțiune')

    def test_create_rejects_blank_name(self):
        with self.assertRaises(CategoryValidationError):
            self.service.create('   ')

    def test_update_and_delete_delegate_to_repository(self):
        category = self.service.create('Educație')
        updated = self.service.update(category['id'], 'Știință')
        self.assertEqual(updated['nume'], 'Știință')
        self.assertEqual(self.service.delete(category['id']), updated)
        self.assertEqual(self.service.get_all(), [])

    def test_reads_use_detached_snapshots(self):
        repository = FakeCategoryRepository()
        repository.add_categorie('Ficțiune', None)
        repository.get_toate_categoriile = Mock(wraps=repository.get_toate_categoriile)
        service = CategoryService(repository, MemoryCache())
        service.get_all()[0]['nume'] = 'Modificat local'
        self.assertEqual(service.get_all()[0]['nume'], 'Ficțiune')
        repository.get_toate_categoriile.assert_called_once()

    def test_application_session_commit_invalidates_cached_data(self):
        engine = create_engine('sqlite://')
        session = SessionLocal(bind=engine)
        try:
            cache.get_or_load('test', lambda: 'old')
            session.commit()
            self.assertEqual(cache.get_or_load('test', lambda: 'new'), 'new')
        finally:
            session.close()
            engine.dispose()
            cache.clear()


if __name__ == '__main__':
    unittest.main()
