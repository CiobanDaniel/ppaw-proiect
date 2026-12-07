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

    def __init__(self, repository: CategoriiAccessor):
        self._repository = repository

    @staticmethod
    def _normalized_name(name: str) -> str:
        normalized = name.strip()
        if not normalized:
            raise CategoryValidationError('Numele categoriei este obligatoriu.')
        return normalized

    def get_all(self):
        return self._repository.get_toate_categoriile()

    def get_by_id(self, category_id: int):
        return self._repository.get_categorie_by_id(category_id)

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
