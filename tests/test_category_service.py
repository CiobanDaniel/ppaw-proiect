import unittest

from backend.services.categories import CategoryService, CategoryValidationError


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


if __name__ == '__main__':
    unittest.main()
