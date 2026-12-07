"""Reguli de domeniu pentru gestionarea categoriilor."""

from typing import Optional

from sqlalchemy.exc import IntegrityError

try:
    from ..crud import CategoriiAccessor
except ImportError:
    from crud import CategoriiAccessor


class CategoryValidationError(ValueError):
    """Datele categoriei nu respectă regula de domeniu."""


class CategoryService:
    """Business Layer injectat între rute și accesul SQLAlchemy la categorii."""

    def __init__(self, repository: CategoriiAccessor, cache=None):
        self._repository = repository
        self._cache = cache

    @staticmethod
    def _snapshot(category):
        if category is None:
            return None
        if isinstance(category, dict):
            return dict(category)
        return {'id': category.id, 'nume': category.nume, 'descriere': category.descriere}

    @staticmethod
    def _normalized_name(name: str) -> str:
        normalized = name.strip()
        if not normalized:
            raise CategoryValidationError('Numele categoriei este obligatoriu.')
        return normalized

    def get_all(self):
        if self._cache is None:
            return self._repository.get_toate_categoriile()
        return self._cache.get_or_load('categories:all', lambda: [
            self._snapshot(item) for item in self._repository.get_toate_categoriile()
        ])

    def get_by_id(self, category_id: int):
        if self._cache is None:
            return self._repository.get_categorie_by_id(category_id)
        return self._cache.get_or_load(f'categories:{category_id}', lambda: self._snapshot(
            self._repository.get_categorie_by_id(category_id)))

    def create(self, name: str, description: Optional[str] = None):
        try:
            return self._repository.add_categorie(self._normalized_name(name), description)
        except IntegrityError:
            self._repository.db.rollback()
            raise

    def update(self, category_id: int, name: str, description: Optional[str] = None):
        try:
            return self._repository.update_categorie(category_id, self._normalized_name(name), description)
        except IntegrityError:
            self._repository.db.rollback()
            raise

    def delete(self, category_id: int):
        return self._repository.hard_delete(category_id)
