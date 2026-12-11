"""Fișiere media accesibile exclusiv proprietarului unei revizii."""

from datetime import UTC, datetime
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user
    from ..api_dependencies import get_db
    from ..chapter_images import MAX_IMAGE_BYTES, MAX_IMAGES_PER_CHAPTER, image_type
    from ..models import ImagineRevizie, RevizieCarte, Utilizatori
    from ..services.book_revisions import BookRevisions
except ImportError:
    from account_router import require_user
    from api_dependencies import get_db
    from chapter_images import MAX_IMAGE_BYTES, MAX_IMAGES_PER_CHAPTER, image_type
    from models import ImagineRevizie, RevizieCarte, Utilizatori
    from services.book_revisions import BookRevisions


router = APIRouter(prefix='/api/studio', tags=['Imagini revizie'])


def chapter_key(chapter):
    return f"p:{chapter['id']}" if chapter.get('id') is not None else f"n:{chapter['cheie_noua']}"


@router.post('/carti/{book_id}/revizie/imagini', status_code=201)
async def upload_revision_image(
    book_id: int, request: Request, fisier: UploadFile = File(...),
    capitol_cheie: str = Form(..., max_length=50), versiune: int = Form(..., ge=1),
    text_alternativ: str = Form('', max_length=250),
    user: Utilizatori = Depends(require_user), db: Session = Depends(get_db),
):
    origin = request.headers.get('origin')
    if origin and urlsplit(origin).netloc.lower() != request.headers.get('host', '').lower():
        raise HTTPException(403, 'Origine nepermisă.')
    if not BookRevisions(db)._book(user.id, book_id):
        raise HTTPException(404, 'Cartea nu este disponibilă.')
    revision = db.get(RevizieCarte, book_id, with_for_update=True)
    if not revision or revision.continut_schita['versiune'] != versiune:
        raise HTTPException(409, 'Revizia s-a schimbat. Redeschide-o înainte de încărcare.')
    draft = revision.continut_schita
    target = next((chapter for chapter in draft['capitole'] if chapter_key(chapter) == capitol_cheie), None)
    if not target:
        raise HTTPException(404, 'Salvează capitolul în revizie înainte de încărcare.')
    if len(target['imagini']) >= MAX_IMAGES_PER_CHAPTER:
        raise HTTPException(422, 'Un capitol poate avea maximum 30 de imagini.')
    data = await fisier.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(413, 'Imaginea poate avea maximum 5 MiB.')
    mime = image_type(data)
    if not mime:
        raise HTTPException(415, 'Folosește o imagine PNG, JPEG sau WebP.')
    image = ImagineRevizie(id_carte=book_id, capitol_cheie=capitol_cheie, tip_mime=mime,
                           date=data, text_alternativ=text_alternativ.strip())
    db.add(image)
    db.flush()
    metadata = {'id': image.id, 'sursa': 'revizie', 'pozitie': len(target['imagini']) + 1,
                'text_alternativ': image.text_alternativ}
    updated = [{**chapter, 'imagini': [*chapter['imagini'], metadata]} if chapter_key(chapter) == capitol_cheie
               else chapter for chapter in draft['capitole']]
    revision.continut_schita = {**draft, 'capitole': updated, 'versiune': versiune + 1}
    revision.data_actualizarii = datetime.now(UTC)
    db.commit()
    return revision.continut_schita


@router.get('/revizie-imagini/{image_id}')
def read_revision_image(image_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    image = db.get(ImagineRevizie, image_id)
    if not image or not BookRevisions(db)._book(user.id, image.id_carte):
        raise HTTPException(404, 'Imaginea nu a fost găsită.')
    return Response(content=image.date, media_type=image.tip_mime,
                    headers={'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'private, no-store',
                             'Content-Security-Policy': "default-src 'none'; sandbox"})
