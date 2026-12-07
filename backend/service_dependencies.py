"""Compoziția dependențelor pentru Business Layer-ul FastAPI."""

from fastapi import Depends
from sqlalchemy.orm import Session

try:
    from .api_dependencies import get_db
    from .crud import CategoriiAccessor
    from .services.categories import CategoryService
except ImportError:
    from api_dependencies import get_db
    from crud import CategoriiAccessor
    from services.categories import CategoryService


def get_categories_service(db: Session = Depends(get_db)) -> CategoryService:
    """Creează un serviciu pe cerere, legat de sesiunea SQLAlchemy curentă."""
    return CategoryService(CategoriiAccessor(db))
