"""EPUB-uri descărcabile, fără despachetare pe server."""

from io import BytesIO
from pathlib import PurePosixPath
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile, ZIP_STORED

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..chapter_images import lock_editable_book
    from ..models import Capitole, Carti, EpubCapitol, Utilizatori
    from ..services.chapter_access import can_access
    from ..services.epub_reader import EpubReadError, extract_epub_sections
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from chapter_images import lock_editable_book
    from models import Capitole, Carti, EpubCapitol, Utilizatori
    from services.chapter_access import can_access
    from services.epub_reader import EpubReadError, extract_epub_sections

router = APIRouter(prefix='/api/epub', tags=['EPUB'])
MAX_EPUB_BYTES = 20 * 1024 * 1024
MAX_UNCOMPRESSED = 200 * 1024 * 1024


def looks_like_epub(data):
    try:
        with ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            if not entries or len(entries) > 5000 or entries[0].filename != 'mimetype':
                return False
            names = [entry.filename for entry in entries]
            if len(set(names)) != len(names) or 'META-INF/container.xml' not in names:
                return False
            if any(entry.flag_bits & 1 or '\\' in entry.filename or ':' in entry.filename or PurePosixPath(entry.filename).is_absolute()
                   or '..' in PurePosixPath(entry.filename).parts for entry in entries):
                return False
            if sum(entry.file_size for entry in entries) > MAX_UNCOMPRESSED:
                return False
            mimetype = entries[0]
            return (mimetype.compress_type == ZIP_STORED and mimetype.file_size == 20
                    and archive.read(mimetype) == b'application/epub+zip')
    except (BadZipFile, OSError, ValueError, RuntimeError):
        return False


@router.post('/capitol/{chapter_id}', status_code=201)
async def upload_epub(chapter_id: int, request: Request, fisier: UploadFile = File(...),
                      user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    origin = request.headers.get('origin')
    if origin and urlsplit(origin).netloc.lower() != request.headers.get('host', '').lower():
        raise HTTPException(403, 'Origine nepermisă.')
    lock_editable_book(db, user.id, chapter_id)
    if db.get(EpubCapitol, chapter_id):
        raise HTTPException(409, 'Capitolul are deja un EPUB.')
    data = await fisier.read(MAX_EPUB_BYTES + 1)
    if len(data) > MAX_EPUB_BYTES:
        raise HTTPException(413, 'Fișierul poate avea maximum 20 MiB.')
    if not looks_like_epub(data):
        raise HTTPException(415, 'Folosește un fișier EPUB cu structură de bază validă.')
    db.add(EpubCapitol(id_capitol=chapter_id, dimensiune=len(data), date=data))
    db.commit()
    return {'dimensiune': len(data)}


@router.post('/capitol/{chapter_id}/stergere', dependencies=[Depends(same_origin)])
def delete_epub(chapter_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    lock_editable_book(db, user.id, chapter_id)
    epub = db.get(EpubCapitol, chapter_id)
    if not epub:
        raise HTTPException(404, 'EPUB-ul nu a fost găsit.')
    db.delete(epub); db.commit()
    return {'mesaj': 'EPUB-ul a fost șters.'}


@router.get('/capitol/{chapter_id}')
def download_epub(chapter_id: int, request: Request, db: Session = Depends(get_db)):
    row = db.query(EpubCapitol, Capitole, Carti).join(Capitole, Capitole.id == EpubCapitol.id_capitol).join(
        Carti, Carti.id == Capitole.id_carte).filter(EpubCapitol.id_capitol == chapter_id,
        Capitole.este_sters.is_(False), Carti.este_sters.is_(False)).first()
    if not row:
        raise HTTPException(404, 'EPUB-ul nu a fost găsit.')
    epub, chapter, book = row
    if not can_access(db, request, chapter, book):
        raise HTTPException(404, 'EPUB-ul nu a fost găsit.')
    return Response(content=epub.date, media_type='application/epub+zip', headers={
        'Content-Disposition': f'attachment; filename="capitol-{chapter_id}.epub"',
        'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'private, no-store',
        'Content-Security-Policy': "default-src 'none'; sandbox",
    })


@router.get('/capitol/{chapter_id}/citire')
def read_epub(chapter_id: int, request: Request, db: Session = Depends(get_db)):
    response = download_epub(chapter_id, request, db)
    try:
        sections = extract_epub_sections(response.body)
    except EpubReadError as exc:
        raise HTTPException(422, str(exc)) from exc
    from fastapi.responses import JSONResponse
    return JSONResponse({'sectiuni': sections}, headers={'Cache-Control': 'private, no-store'})
