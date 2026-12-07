"""Încărcare și acces controlat la imaginile unui capitol."""

from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

try:
    from .access_sessions import ACCESS_COOKIE_NAME, AccessSessionService
    from .account_router import require_user, same_origin
    from .api_dependencies import get_db
    from .models import Capitole, Carti, ImaginiCapitol, ProfilAutor, Utilizatori
    from .services.image_references import referenced_image_ids
except ImportError:
    from access_sessions import ACCESS_COOKIE_NAME, AccessSessionService
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from models import Capitole, Carti, ImaginiCapitol, ProfilAutor, Utilizatori
    from services.image_references import referenced_image_ids


router = APIRouter(prefix='/api/imagini', tags=['Imagini capitole'])
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGES_PER_CHAPTER = 30


class ImageOrder(BaseModel):
    model_config = ConfigDict(extra='forbid')
    ids: list[int] = Field(max_length=MAX_IMAGES_PER_CHAPTER)


def lock_editable_book(db, user_id, chapter_id):
    profile = db.get(ProfilAutor, user_id)
    if not profile or profile.stare_creator == 'suspendat':
        raise HTTPException(403, 'Profilul de creator nu permite modificări.')
    book = db.query(Carti).join(Capitole, Capitole.id_carte == Carti.id).filter(
        Capitole.id == chapter_id, Capitole.este_sters.is_(False), Capitole.stare == 'ciorna',
        Carti.id_autor == user_id, Carti.este_sters.is_(False), Carti.stare == 'ciorna',
    ).with_for_update(of=Carti).first()
    if not book:
        raise HTTPException(404, 'Capitolul nu există sau nu poate fi modificat.')
    return book


def ordered_metadata(images):
    return [{'id': image.id, 'pozitie': image.pozitie, 'text_alternativ': image.text_alternativ} for image in images]


def image_type(data: bytes) -> str | None:
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if data.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if len(data) >= 12 and data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'image/webp'
    return None


@router.post('/capitol/{chapter_id}', status_code=201)
async def upload_image(
    chapter_id: int, request: Request, fisier: UploadFile = File(...),
    text_alternativ: str = Form('', max_length=250),
    user: Utilizatori = Depends(require_user), db: Session = Depends(get_db),
):
    origin = request.headers.get('origin')
    if origin and urlsplit(origin).netloc.lower() != request.headers.get('host', '').lower():
        raise HTTPException(403, 'Origine nepermisă.')
    # Blocarea cărții serializează încărcarea cu publicarea.
    lock_editable_book(db, user.id, chapter_id)
    data = await fisier.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(413, 'Imaginea poate avea maximum 5 MiB.')
    mime = image_type(data)
    if not mime:
        raise HTTPException(415, 'Folosește o imagine PNG, JPEG sau WebP.')
    count, position = db.query(func.count(ImaginiCapitol.id), func.max(ImaginiCapitol.pozitie)).filter(
        ImaginiCapitol.id_capitol == chapter_id,
    ).one()
    if count >= MAX_IMAGES_PER_CHAPTER:
        raise HTTPException(422, 'Un capitol poate avea maximum 30 de imagini.')
    image = ImaginiCapitol(id_capitol=chapter_id, pozitie=(position or 0) + 1,
                           tip_mime=mime, date=data, text_alternativ=text_alternativ.strip())
    db.add(image)
    db.commit()
    db.refresh(image)
    return {'id': image.id, 'pozitie': image.pozitie, 'text_alternativ': image.text_alternativ}


@router.post('/capitol/{chapter_id}/ordine', dependencies=[Depends(same_origin)])
def reorder_images(chapter_id: int, payload: ImageOrder, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    lock_editable_book(db, user.id, chapter_id)
    images = db.query(ImaginiCapitol).filter(
        ImaginiCapitol.id_capitol == chapter_id,
    ).order_by(ImaginiCapitol.pozitie).with_for_update().all()
    by_id = {image.id: image for image in images}
    if len(payload.ids) != len(images) or len(set(payload.ids)) != len(images) or set(payload.ids) != set(by_id):
        raise HTTPException(409, 'Lista imaginilor s-a schimbat. Reîncarcă pagina și încearcă din nou.')
    # Poziții temporare pozitive evită conflictele cu indexul unic în timpul permutării.
    offset = max((image.pozitie for image in images), default=0) + len(images)
    for index, image_id in enumerate(payload.ids, 1):
        by_id[image_id].pozitie = offset + index
    db.flush()
    for index, image_id in enumerate(payload.ids, 1):
        by_id[image_id].pozitie = index
    db.commit()
    return ordered_metadata([by_id[image_id] for image_id in payload.ids])


@router.post('/capitol/{chapter_id}/{image_id}/stergere', dependencies=[Depends(same_origin)])
def delete_image(chapter_id: int, image_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    lock_editable_book(db, user.id, chapter_id)
    image = db.query(ImaginiCapitol).filter(
        ImaginiCapitol.id == image_id, ImaginiCapitol.id_capitol == chapter_id,
    ).with_for_update().first()
    if not image:
        raise HTTPException(404, 'Imaginea nu a fost găsită.')
    chapter = db.query(Capitole).filter(Capitole.id == chapter_id).first()
    if chapter and image_id in referenced_image_ids(chapter.continut, chapter.format_continut):
        raise HTTPException(409, 'Elimină întâi imaginea din textul capitolului și salvează modificările.')
    db.delete(image)
    db.commit()
    return {'mesaj': 'Imaginea a fost ștearsă.'}


@router.get('/{image_id}')
def get_image(image_id: int, request: Request, db: Session = Depends(get_db)):
    row = db.query(ImaginiCapitol, Capitole, Carti).join(
        Capitole, Capitole.id == ImaginiCapitol.id_capitol,
    ).join(Carti, Carti.id == Capitole.id_carte).filter(
        ImaginiCapitol.id == image_id,
        Capitole.este_sters.is_(False), Carti.este_sters.is_(False),
    ).first()
    if not row:
        raise HTTPException(404, 'Imaginea nu a fost găsită.')
    image, chapter, book = row
    public = book.stare == 'publicat' and chapter.stare == 'publicat' and chapter.este_gratuit
    if not public:
        session = AccessSessionService(db).get_active_session(request.cookies.get(ACCESS_COOKIE_NAME))
        owner = db.query(Utilizatori).filter(
            Utilizatori.id == book.id_autor, Utilizatori.este_sters.is_(False),
            Utilizatori.stare_cont == 'activ',
        ).first()
        if not session or not owner or session.id_utilizator != owner.id:
            raise HTTPException(404, 'Imaginea nu a fost găsită.')
    return Response(content=image.date, media_type=image.tip_mime,
                    headers={'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'private, no-store',
                             'Content-Security-Policy': "default-src 'none'; sandbox"})
