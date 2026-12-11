"""Compoziția dependențelor pentru Business Layer-ul FastAPI."""

from fastapi import Depends
from sqlalchemy.orm import Session

try:
    from .api_dependencies import get_db
    from .crud import CategoriiAccessor
    from .services.categories import CategoryService
    from .services.memory_cache import cache
except ImportError:
    from api_dependencies import get_db
    from crud import CategoriiAccessor
    from services.categories import CategoryService
    from services.memory_cache import cache


def get_cache():
    return cache


def get_categories_service(db: Session = Depends(get_db), local_cache=Depends(get_cache)) -> CategoryService:
    """Creează un serviciu pe cerere, legat de sesiunea SQLAlchemy curentă."""
    return CategoryService(CategoriiAccessor(db), local_cache)
