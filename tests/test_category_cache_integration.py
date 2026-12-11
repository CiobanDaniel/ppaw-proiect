import unittest

from sqlalchemy import create_engine

from backend.crud import CategoriiAccessor, SessionLocal
from backend.models import Base, Categorii
from backend.services.categories import CategoryService
from backend.services.memory_cache import cache


class CategoryCacheIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite://')
        Categorii.__table__.create(self.engine)
        with self.engine.begin() as connection:
            connection.exec_driver_sql('CREATE TABLE carti (id INTEGER PRIMARY KEY, titlu TEXT, id_autor INTEGER, descriere TEXT, url_imagine_coperta TEXT, stare TEXT, data_crearii TEXT, este_sters BOOLEAN)')
        Base.metadata.tables['categorii_carti'].create(self.engine)
        self.db = SessionLocal(bind=self.engine)
        cache.clear()
        self.service = CategoryService(CategoriiAccessor(self.db), cache)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()
        cache.clear()

    def test_create_update_and_delete_invalidate_list_and_detail(self):
        self.assertEqual(self.service.get_all(), [])
        created = self.service.create('Prima', 'Descriere')
        category_id = created.id
        self.assertEqual(self.service.get_all()[0]['nume'], 'Prima')
        self.assertEqual(self.service.get_by_id(category_id)['nume'], 'Prima')
        self.service.update(category_id, 'Actualizată')
        self.assertEqual(self.service.get_all()[0]['nume'], 'Actualizată')
        self.assertEqual(self.service.get_by_id(category_id)['nume'], 'Actualizată')
        self.service.delete(category_id)
        self.assertEqual(self.service.get_all(), [])
        self.assertIsNone(self.service.get_by_id(category_id))
