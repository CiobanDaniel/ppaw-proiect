"""API-ul studioului personal de creator."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..models import Utilizatori
    from ..services.creator_studio import CreatorStudio
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from models import Utilizatori
    from services.creator_studio import CreatorStudio


router = APIRouter(prefix='/api/studio', tags=['Studio creator'], dependencies=[Depends(same_origin)])


class DraftData(BaseModel):
    model_config = ConfigDict(extra='forbid')
    titlu: str = Field(min_length=1, max_length=150)
    descriere: str = Field(default='', max_length=5000)


def serialize_book(book):
    return {'id': book.id, 'titlu': book.titlu, 'descriere': book.descriere, 'stare': book.stare}


@router.get('/carti')
def my_books(user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    return [serialize_book(book) for book in CreatorStudio(db).list_books(user.id)]


@router.post('/carti', status_code=201)
def create_draft(payload: DraftData, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    book = CreatorStudio(db).create_draft(user.id, payload.titlu, payload.descriere)
    return serialize_book(book)


@router.post('/carti/{book_id}')
def update_draft(book_id: int, payload: DraftData, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    book = CreatorStudio(db).update_draft(user.id, book_id, payload.titlu, payload.descriere)
    if not book:
        raise HTTPException(404, 'Schița nu există sau nu poate fi modificată.')
    return serialize_book(book)


@router.post('/carti/{book_id}/publicare')
def publish_draft(book_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    book = CreatorStudio(db).publish_draft(user.id, book_id)
    if not book:
        raise HTTPException(404, 'Schița nu există sau a fost deja publicată.')
    return serialize_book(book)
