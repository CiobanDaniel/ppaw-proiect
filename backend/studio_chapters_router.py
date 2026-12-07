"""Endpointuri pentru capitolele schițelor din studioul personal."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

try:
    from .account_router import require_user, same_origin
    from .api_dependencies import get_db
    from .models import Utilizatori
    from .services.studio_chapters import StudioChapters
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from models import Utilizatori
    from services.studio_chapters import StudioChapters


router = APIRouter(prefix='/api/studio/carti', tags=['Studio creator'], dependencies=[Depends(same_origin)])


class ChapterData(BaseModel):
    model_config = ConfigDict(extra='forbid')
    numar: int = Field(ge=1, le=2147483647)
    titlu: str = Field(min_length=1, max_length=150)
    continut: str = Field(default='', max_length=200000)


def serialize(chapter):
    return {'id': chapter.id, 'numar': chapter.numar_capitol, 'titlu': chapter.titlu,
            'continut': chapter.continut, 'stare': chapter.stare}


@router.get('/{book_id}/capitole')
def list_chapters(book_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    chapters = StudioChapters(db).list_chapters(user.id, book_id)
    if chapters is None:
        raise HTTPException(404, 'Schița nu există sau nu poate fi modificată.')
    return [serialize(chapter) for chapter in chapters]


@router.post('/{book_id}/capitole', status_code=201)
def create_chapter(book_id: int, payload: ChapterData, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    chapter = StudioChapters(db).save(user.id, book_id, payload.numar, payload.titlu, payload.continut)
    if not chapter:
        raise HTTPException(404, 'Schița nu există sau nu poate fi modificată.')
    return serialize(chapter)


@router.post('/{book_id}/capitole/{chapter_id}')
def update_chapter(book_id: int, chapter_id: int, payload: ChapterData, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    chapter = StudioChapters(db).save(user.id, book_id, payload.numar, payload.titlu, payload.continut, chapter_id)
    if not chapter:
        raise HTTPException(404, 'Capitolul nu există sau nu poate fi modificat.')
    return serialize(chapter)
