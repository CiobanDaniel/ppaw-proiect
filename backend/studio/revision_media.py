"""EPUB și video private, gestionate în revizii."""

from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..chapter_epubs import MAX_EPUB_BYTES, looks_like_epub
    from ..chapter_videos import MAX_VIDEO_BYTES, byte_range
    from ..models import MediaRevizie, Utilizatori
    from .revision_ebooks import EbookChange, get_target, update_revision
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from chapter_epubs import MAX_EPUB_BYTES, looks_like_epub
    from chapter_videos import MAX_VIDEO_BYTES, byte_range
    from models import MediaRevizie, Utilizatori
    from studio.revision_ebooks import EbookChange, get_target, update_revision

router = APIRouter(prefix='/api/studio/carti', tags=['Media revizie'])
MediaKind = Literal['epub', 'video']


@router.post('/{book_id}/revizie/media/{kind}', status_code=201)
async def upload_media(book_id: int, kind: MediaKind, request: Request, fisier: UploadFile = File(...),
                       capitol_cheie: str = Form(..., max_length=50), versiune: int = Form(..., ge=1),
                       user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    origin = request.headers.get('origin')
    if origin and urlsplit(origin).netloc.lower() != request.headers.get('host', '').lower():
        raise HTTPException(403, 'Origine nepermisă.')
    revision, _ = get_target(db, user.id, book_id, capitol_cheie, versiune)
    maximum = MAX_EPUB_BYTES if kind == 'epub' else MAX_VIDEO_BYTES
    data = await fisier.read(maximum + 1)
    if len(data) > maximum:
        raise HTTPException(413, 'Fișierul depășește limita permisă.')
    valid = looks_like_epub(data) if kind == 'epub' else len(data) >= 12 and data[4:8] == b'ftyp'
    if not valid:
        raise HTTPException(415, 'Formatul fișierului nu este valid.')
    staged = db.get(MediaRevizie, (book_id, capitol_cheie, kind))
    if staged:
        staged.date, staged.dimensiune = data, len(data)
    else:
        db.add(MediaRevizie(id_carte=book_id, capitol_cheie=capitol_cheie, tip=kind, date=data, dimensiune=len(data)))
    update_revision(revision, capitol_cheie, {'sursa': 'revizie', 'dimensiune': len(data)}, kind)
    db.commit()
    return revision.continut_schita


@router.post('/{book_id}/revizie/media/{kind}/stergere', dependencies=[Depends(same_origin)])
def remove_media(book_id: int, kind: MediaKind, payload: EbookChange,
                 user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    revision, target = get_target(db, user.id, book_id, payload.capitol_cheie, payload.versiune)
    if not target.get(kind):
        raise HTTPException(404, 'Fișierul nu există în revizie.')
    staged = db.get(MediaRevizie, (book_id, payload.capitol_cheie, kind))
    if staged:
        db.delete(staged)
    update_revision(revision, payload.capitol_cheie, None, kind)
    db.commit()
    return revision.continut_schita


@router.get('/{book_id}/revizie/media/{kind}')
def read_media(book_id: int, kind: MediaKind, capitol_cheie: str, request: Request,
               user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    _, target = get_target(db, user.id, book_id, capitol_cheie)
    staged = db.get(MediaRevizie, (book_id, capitol_cheie, kind))
    if not target.get(kind) or target[kind].get('sursa') != 'revizie' or not staged:
        raise HTTPException(404, 'Fișierul nu a fost găsit.')
    headers = {'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'private, no-store',
               'Content-Security-Policy': "default-src 'none'; sandbox"}
    if kind == 'epub':
        headers['Content-Disposition'] = 'attachment; filename="revizie.epub"'
        return Response(content=staged.date, media_type='application/epub+zip', headers=headers)
    data = staged.date
    header = request.headers.get('range')
    headers['Accept-Ranges'] = 'bytes'
    try:
        start, end = byte_range(header, len(data)) if header else (0, len(data) - 1)
    except ValueError:
        return Response(status_code=416, headers={'Content-Range': f'bytes */{len(data)}', 'Accept-Ranges': 'bytes'})
    if header:
        headers['Content-Range'] = f'bytes {start}-{end}/{len(data)}'
    return Response(content=data[start:end + 1], status_code=206 if header else 200, media_type='video/mp4', headers=headers)
