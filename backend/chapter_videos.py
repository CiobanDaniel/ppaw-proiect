"""Video MP4 în schițe și redare controlată a conținutului public."""

import re
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

try:
    from .access_sessions import ACCESS_COOKIE_NAME, AccessSessionService
    from .account_router import require_user, same_origin
    from .api_dependencies import get_db
    from .chapter_images import lock_editable_book
    from .models import Capitole, Carti, Utilizatori, VideoCapitol
except ImportError:
    from access_sessions import ACCESS_COOKIE_NAME, AccessSessionService
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from chapter_images import lock_editable_book
    from models import Capitole, Carti, Utilizatori, VideoCapitol

router = APIRouter(prefix='/api/video', tags=['Video'])
MAX_VIDEO_BYTES = 50 * 1024 * 1024


def byte_range(header, size):
    match = re.fullmatch(r'bytes=(\d*)-(\d*)', header)
    if not match or not any(match.groups()):
        raise ValueError('Interval invalid')
    start, end = match.groups()
    if not start:
        suffix = int(end)
        if suffix <= 0:
            raise ValueError('Interval invalid')
        return max(0, size - suffix), size - 1
    start = int(start)
    end = min(int(end), size - 1) if end else size - 1
    if start >= size or end < start:
        raise ValueError('Interval invalid')
    return start, end


@router.post('/capitol/{chapter_id}', status_code=201)
async def upload_video(chapter_id: int, request: Request, fisier: UploadFile = File(...),
                       user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    origin = request.headers.get('origin')
    if origin and urlsplit(origin).netloc.lower() != request.headers.get('host', '').lower():
        raise HTTPException(403, 'Origine nepermisă.')
    lock_editable_book(db, user.id, chapter_id)
    if db.get(VideoCapitol, chapter_id):
        raise HTTPException(409, 'Capitolul are deja un video.')
    data = await fisier.read(MAX_VIDEO_BYTES + 1)
    if len(data) > MAX_VIDEO_BYTES:
        raise HTTPException(413, 'Fișierul poate avea maximum 50 MiB.')
    if len(data) < 12 or data[4:8] != b'ftyp':
        raise HTTPException(415, 'Folosește un fișier MP4.')
    db.add(VideoCapitol(id_capitol=chapter_id, dimensiune=len(data), date=data))
    db.commit()
    return {'dimensiune': len(data)}


@router.post('/capitol/{chapter_id}/stergere', dependencies=[Depends(same_origin)])
def delete_video(chapter_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    lock_editable_book(db, user.id, chapter_id)
    video = db.get(VideoCapitol, chapter_id)
    if not video:
        raise HTTPException(404, 'Video-ul nu a fost găsit.')
    db.delete(video)
    db.commit()
    return {'mesaj': 'Video-ul a fost șters.'}


@router.get('/capitol/{chapter_id}')
def stream_video(chapter_id: int, request: Request, db: Session = Depends(get_db)):
    row = db.query(VideoCapitol.dimensiune, Capitole, Carti).join(
        Capitole, Capitole.id == VideoCapitol.id_capitol,
    ).join(Carti, Carti.id == Capitole.id_carte).filter(
        VideoCapitol.id_capitol == chapter_id, Capitole.este_sters.is_(False), Carti.este_sters.is_(False),
    ).first()
    if not row:
        raise HTTPException(404, 'Video-ul nu a fost găsit.')
    size, chapter, book = row
    public = book.stare == 'publicat' and chapter.stare == 'publicat' and chapter.este_gratuit
    if not public:
        session = AccessSessionService(db).get_active_session(request.cookies.get(ACCESS_COOKIE_NAME))
        owner = db.query(Utilizatori).filter(Utilizatori.id == book.id_autor,
            Utilizatori.este_sters.is_(False), Utilizatori.stare_cont == 'activ').first()
        if not session or not owner or session.id_utilizator != owner.id:
            raise HTTPException(404, 'Video-ul nu a fost găsit.')
    header = request.headers.get('range')
    try:
        start, end = byte_range(header, size) if header else (0, size - 1)
    except ValueError:
        return Response(status_code=416, headers={'Content-Range': f'bytes */{size}', 'Accept-Ranges': 'bytes'})
    data = db.query(func.substr(VideoCapitol.date, start + 1, end - start + 1)).filter(
        VideoCapitol.id_capitol == chapter_id).scalar()
    headers = {'Accept-Ranges': 'bytes', 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'private, no-store'}
    if header:
        headers['Content-Range'] = f'bytes {start}-{end}/{size}'
    return Response(content=bytes(data), status_code=206 if header else 200, media_type='video/mp4', headers=headers)
