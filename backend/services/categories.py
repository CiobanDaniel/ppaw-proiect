"""Reguli de domeniu pentru gestionarea categoriilor."""

import logging
from typing import Optional

from sqlalchemy.exc import IntegrityError

try:
    from ..crud import CategoriiAccessor
except ImportError:
    from crud import CategoriiAccessor


class CategoryValidationError(ValueError):
    """Datele categoriei nu respectă regula de domeniu."""


logger = logging.getLogger('uvicorn.error.ppaw.categories')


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
            category = self._repository.add_categorie(self._normalized_name(name), description)
        except IntegrityError:
            self._repository.db.rollback()
            logger.warning('Crearea categoriei a eșuat: conflict de integritate')
            raise
        except Exception as exc:
            logger.warning('Crearea categoriei a eșuat: %s', type(exc).__name__)
            raise
        logger.info('Categorie creată id=%s', self._snapshot(category)['id'])
        return category

    def update(self, category_id: int, name: str, description: Optional[str] = None):
        try:
            category = self._repository.update_categorie(category_id, self._normalized_name(name), description)
        except IntegrityError:
            self._repository.db.rollback()
            logger.warning('Actualizarea categoriei id=%s a eșuat: conflict de integritate', category_id)
            raise
        except Exception as exc:
            logger.warning('Actualizarea categoriei id=%s a eșuat: %s', category_id, type(exc).__name__)
            raise
        if category:
            logger.info('Categorie actualizată id=%s', category_id)
        return category

    def delete(self, category_id: int):
        try:
            category = self._repository.hard_delete(category_id)
        except Exception as exc:
            logger.warning('Ștergerea categoriei id=%s a eșuat: %s', category_id, type(exc).__name__)
            raise
        if category:
            logger.info('Categorie ștearsă id=%s', category_id)
        return category
