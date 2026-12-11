"""Revizii private pentru lucrările publicate ale utilizatorului curent."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..models import Utilizatori
    from ..services.book_revisions import BookRevisions
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from models import Utilizatori
    from services.book_revisions import BookRevisions


router = APIRouter(prefix='/api/studio/carti', tags=['Revizii'], dependencies=[Depends(same_origin)])


class ChapterRevision(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: int | None = Field(default=None, gt=0)
    cheie_noua: UUID | None = None
    numar: int | None = Field(default=None, ge=1, le=2147483647)
    imagini_ids: list[int] | None = Field(default=None, max_length=30)
    imagini_chei: list[str] | None = Field(default=None, max_length=30)
    titlu: str = Field(min_length=1, max_length=150)
    continut: str = Field(max_length=200000)
    format_continut: Literal['text', 'markdown']


class RevisionData(BaseModel):
    model_config = ConfigDict(extra='forbid')
    versiune: int = Field(ge=1)
    titlu: str = Field(min_length=1, max_length=150)
    descriere: str = Field(default='', max_length=5000)
    capitole: list[ChapterRevision] = Field(max_length=500)


class PublishData(BaseModel):
    model_config = ConfigDict(extra='forbid')
    versiune: int = Field(ge=1)


def must_exist(value):
    if value is None:
        raise HTTPException(404, 'Cartea publicată nu există sau nu este disponibilă.')
    return value


@router.post('/{book_id}/revizie')
def open_revision(book_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    return must_exist(BookRevisions(db).open(user.id, book_id))


@router.post('/{book_id}/revizie/salvare')
def save_revision(book_id: int, payload: RevisionData, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    return must_exist(BookRevisions(db).save(user.id, book_id, payload.model_dump(mode='json')))


@router.post('/{book_id}/revizie/publicare')
def publish_revision(book_id: int, payload: PublishData, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    book = must_exist(BookRevisions(db).publish(user.id, book_id, payload.versiune))
    return {'id': book.id, 'titlu': book.titlu, 'descriere': book.descriere, 'stare': book.stare}


@router.post('/{book_id}/revizie/resetare')
def reset_revision(book_id: int, payload: PublishData, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    return must_exist(BookRevisions(db).reset(user.id, book_id, payload.versiune))
