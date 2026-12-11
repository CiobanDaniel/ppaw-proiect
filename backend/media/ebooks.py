"""PDF-uri de capitol, cu aceleași reguli de acces ca readerul."""

from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..chapter_images import lock_editable_book
    from ..models import Capitole, Carti, EbookCapitol, Utilizatori
    from ..services.chapter_access import can_access
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from chapter_images import lock_editable_book
    from models import Capitole, Carti, EbookCapitol, Utilizatori
    from services.chapter_access import can_access


router = APIRouter(prefix='/api/ebookuri', tags=['Ebook-uri'])
MAX_PDF_BYTES = 20 * 1024 * 1024


def looks_like_pdf(data: bytes) -> bool:
    return data.startswith(b'%PDF-') and b'%%EOF' in data[-1024:]


@router.post('/capitol/{chapter_id}', status_code=201)
async def upload_pdf(chapter_id: int, request: Request, fisier: UploadFile = File(...),
                     user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    origin = request.headers.get('origin')
    if origin and urlsplit(origin).netloc.lower() != request.headers.get('host', '').lower():
        raise HTTPException(403, 'Origine nepermisă.')
    lock_editable_book(db, user.id, chapter_id)
    if db.get(EbookCapitol, chapter_id):
        raise HTTPException(409, 'Capitolul are deja un PDF. Șterge-l înainte de a încărca altul.')
    data = await fisier.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(413, 'Fișierul poate avea maximum 20 MiB.')
    if not looks_like_pdf(data):
        raise HTTPException(415, 'Fișierul trebuie să aibă structura de bază PDF.')
    ebook = EbookCapitol(id_capitol=chapter_id, dimensiune=len(data), date=data)
    db.add(ebook)
    db.commit()
    return {'id_capitol': chapter_id, 'dimensiune': len(data)}


@router.post('/capitol/{chapter_id}/stergere', dependencies=[Depends(same_origin)])
def delete_pdf(chapter_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    lock_editable_book(db, user.id, chapter_id)
    ebook = db.get(EbookCapitol, chapter_id)
    if not ebook:
        raise HTTPException(404, 'Fișierul nu a fost găsit.')
    db.delete(ebook)
    db.commit()
    return {'mesaj': 'Fișierul a fost șters.'}


@router.get('/capitol/{chapter_id}')
def download_pdf(chapter_id: int, request: Request, db: Session = Depends(get_db), vizualizare: bool = False):
    row = db.query(EbookCapitol, Capitole, Carti).join(
        Capitole, Capitole.id == EbookCapitol.id_capitol,
    ).join(Carti, Carti.id == Capitole.id_carte).filter(
        EbookCapitol.id_capitol == chapter_id,
        Capitole.este_sters.is_(False), Carti.este_sters.is_(False),
    ).first()
    if not row:
        raise HTTPException(404, 'Fișierul nu a fost găsit.')
    ebook, chapter, book = row
    if not can_access(db, request, chapter, book):
        raise HTTPException(404, 'Fișierul nu a fost găsit.')
    return Response(content=ebook.date, media_type='application/pdf', headers={
        'Content-Disposition': f'{"inline" if vizualizare else "attachment"}; filename="capitol-{chapter_id}.pdf"',
        'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'private, no-store',
        'Content-Security-Policy': "default-src 'none'; sandbox",
    })
