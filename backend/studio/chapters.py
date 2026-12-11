"""Endpointuri pentru capitolele schițelor din studioul personal."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..models import EbookCapitol, EpubCapitol, ImaginiCapitol, Utilizatori, VideoCapitol
    from ..services.studio_chapters import StudioChapters
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from models import EbookCapitol, EpubCapitol, ImaginiCapitol, Utilizatori, VideoCapitol
    from services.studio_chapters import StudioChapters


router = APIRouter(prefix='/api/studio/carti', tags=['Studio creator'], dependencies=[Depends(same_origin)])


class ChapterData(BaseModel):
    model_config = ConfigDict(extra='forbid')
    numar: int = Field(ge=1, le=2147483647)
    titlu: str = Field(min_length=1, max_length=150)
    continut: str = Field(default='', max_length=200000)
    format_continut: Literal['text', 'markdown'] | None = None


def serialize(chapter):
    return {'id': chapter.id, 'numar': chapter.numar_capitol, 'titlu': chapter.titlu,
            'continut': chapter.continut, 'format_continut': chapter.format_continut, 'stare': chapter.stare}


@router.get('/{book_id}/capitole')
def list_chapters(book_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    chapters = StudioChapters(db).list_chapters(user.id, book_id)
    if chapters is None:
        raise HTTPException(404, 'Schița nu există sau nu poate fi modificată.')
    ids = [chapter.id for chapter in chapters]
    images = db.query(ImaginiCapitol).filter(ImaginiCapitol.id_capitol.in_(ids)).order_by(ImaginiCapitol.pozitie).all() if ids else []
    ebooks = db.query(EbookCapitol.id_capitol, EbookCapitol.dimensiune).filter(EbookCapitol.id_capitol.in_(ids)).all() if ids else []
    ebook_sizes = {ebook.id_capitol: ebook.dimensiune for ebook in ebooks}
    videos = db.query(VideoCapitol.id_capitol, VideoCapitol.dimensiune).filter(VideoCapitol.id_capitol.in_(ids)).all() if ids else []
    video_sizes = {video.id_capitol: video.dimensiune for video in videos}
    epubs = db.query(EpubCapitol.id_capitol, EpubCapitol.dimensiune).filter(EpubCapitol.id_capitol.in_(ids)).all() if ids else []
    epub_sizes = {epub.id_capitol: epub.dimensiune for epub in epubs}
    return [{**serialize(chapter), 'imagini': [
        {'id': image.id, 'pozitie': image.pozitie, 'text_alternativ': image.text_alternativ}
        for image in images if image.id_capitol == chapter.id
    ], 'ebook': {'dimensiune': ebook_sizes[chapter.id]} if chapter.id in ebook_sizes else None,
        'video': {'dimensiune': video_sizes[chapter.id]} if chapter.id in video_sizes else None,
        'epub': {'dimensiune': epub_sizes[chapter.id]} if chapter.id in epub_sizes else None} for chapter in chapters]


@router.post('/{book_id}/capitole', status_code=201)
def create_chapter(book_id: int, payload: ChapterData, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    chapter = StudioChapters(db).save(user.id, book_id, payload.numar, payload.titlu, payload.continut, content_format=payload.format_continut)
    if not chapter:
        raise HTTPException(404, 'Schița nu există sau nu poate fi modificată.')
    return serialize(chapter)


@router.post('/{book_id}/capitole/{chapter_id}')
def update_chapter(book_id: int, chapter_id: int, payload: ChapterData, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    chapter = StudioChapters(db).save(user.id, book_id, payload.numar, payload.titlu, payload.continut, chapter_id, payload.format_continut)
    if not chapter:
        raise HTTPException(404, 'Capitolul nu există sau nu poate fi modificat.')
    return serialize(chapter)
