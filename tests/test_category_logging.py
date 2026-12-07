import unittest

from tests.test_category_service import FakeCategoryRepository
from backend.services.categories import CategoryService


class CategoryLoggingTests(unittest.TestCase):
    def test_successful_mutations_are_logged_without_input_values(self):
        service = CategoryService(FakeCategoryRepository())
        with self.assertLogs('uvicorn.error.ppaw.categories', level='INFO') as captured:
            category = service.create('private name', 'private description')
            service.update(category['id'], 'new name')
            service.delete(category['id'])
        self.assertEqual(len(captured.output), 3)
        self.assertTrue(all('id=1' in line for line in captured.output))
        self.assertNotIn('private', ' '.join(captured.output))
