"""PDF-uri private atașate capitolelor unei revizii."""

from datetime import UTC, datetime
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..chapter_ebooks import MAX_PDF_BYTES, looks_like_pdf
    from ..models import EbookRevizie, RevizieCarte, Utilizatori
    from .revision_images import chapter_key
    from ..services.book_revisions import BookRevisions
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from chapter_ebooks import MAX_PDF_BYTES, looks_like_pdf
    from models import EbookRevizie, RevizieCarte, Utilizatori
    from studio.revision_images import chapter_key
    from services.book_revisions import BookRevisions

router = APIRouter(prefix='/api/studio/carti', tags=['PDF revizie'])


class EbookChange(BaseModel):
    capitol_cheie: str = Field(max_length=50)
    versiune: int = Field(ge=1)


def get_target(db, user_id, book_id, key, version=None):
    if not BookRevisions(db)._book(user_id, book_id):
        raise HTTPException(404, 'Cartea nu este disponibilă.')
    revision = db.get(RevizieCarte, book_id, with_for_update=True)
    if not revision or (version is not None and revision.continut_schita['versiune'] != version):
        raise HTTPException(409, 'Revizia s-a schimbat. Redeschide-o înainte de modificare.')
    target = next((chapter for chapter in revision.continut_schita['capitole'] if chapter_key(chapter) == key), None)
    if target is None:
        raise HTTPException(404, 'Salvează capitolul în revizie înainte de modificare.')
    return revision, target


def update_revision(revision, key, metadata, field='ebook'):
    draft = revision.continut_schita
    chapters = [{**chapter, field: metadata} if chapter_key(chapter) == key else chapter
                for chapter in draft['capitole']]
    revision.continut_schita = {**draft, 'capitole': chapters, 'versiune': draft['versiune'] + 1}
    revision.data_actualizarii = datetime.now(UTC)


@router.post('/{book_id}/revizie/ebook', status_code=201)
async def upload_revision_pdf(book_id: int, request: Request, fisier: UploadFile = File(...),
                              capitol_cheie: str = Form(..., max_length=50), versiune: int = Form(..., ge=1),
                              user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    origin = request.headers.get('origin')
    if origin and urlsplit(origin).netloc.lower() != request.headers.get('host', '').lower():
        raise HTTPException(403, 'Origine nepermisă.')
    revision, _ = get_target(db, user.id, book_id, capitol_cheie, versiune)
    data = await fisier.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(413, 'Fișierul poate avea maximum 20 MiB.')
    if not looks_like_pdf(data):
        raise HTTPException(415, 'Fișierul trebuie să aibă structura de bază PDF.')
    staged = db.get(EbookRevizie, (book_id, capitol_cheie))
    if staged:
        staged.date, staged.dimensiune = data, len(data)
    else:
        db.add(EbookRevizie(id_carte=book_id, capitol_cheie=capitol_cheie, date=data, dimensiune=len(data)))
    update_revision(revision, capitol_cheie, {'sursa': 'revizie', 'dimensiune': len(data)})
    db.commit()
    return revision.continut_schita


@router.post('/{book_id}/revizie/ebook/stergere', dependencies=[Depends(same_origin)])
def remove_revision_pdf(book_id: int, payload: EbookChange, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    revision, target = get_target(db, user.id, book_id, payload.capitol_cheie, payload.versiune)
    if not target.get('ebook'):
        raise HTTPException(404, 'Capitolul nu are un PDF în revizie.')
    staged = db.get(EbookRevizie, (book_id, payload.capitol_cheie))
    if staged:
        db.delete(staged)
    update_revision(revision, payload.capitol_cheie, None)
    db.commit()
    return revision.continut_schita


@router.get('/{book_id}/revizie/ebook')
def download_revision_pdf(book_id: int, capitol_cheie: str, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    _, target = get_target(db, user.id, book_id, capitol_cheie)
    staged = db.get(EbookRevizie, (book_id, capitol_cheie))
    if not target.get('ebook') or target['ebook'].get('sursa') != 'revizie' or not staged:
        raise HTTPException(404, 'PDF-ul nu a fost găsit.')
    return Response(content=staged.date, media_type='application/pdf', headers={
        'Content-Disposition': 'attachment; filename="revizie.pdf"', 'X-Content-Type-Options': 'nosniff',
        'Cache-Control': 'private, no-store', 'Content-Security-Policy': "default-src 'none'; sandbox",
    })
