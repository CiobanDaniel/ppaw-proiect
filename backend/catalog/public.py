"""Endpoint-uri publice pentru catalog și citirea capitolelor gratuite."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

try:
    from ..access_sessions import ACCESS_COOKIE_NAME, AccessSessionService, set_access_cookie
    from ..api_dependencies import get_db
    from ..services.catalog import CatalogPublicService
    from ..models import EbookCapitol, EpubCapitol, ImaginiCapitol, VideoCapitol
    from ..service_dependencies import get_cache
    from ..services.chapter_access import can_access
except ImportError:
    from access_sessions import ACCESS_COOKIE_NAME, AccessSessionService, set_access_cookie
    from api_dependencies import get_db
    from services.catalog import CatalogPublicService
    from models import EbookCapitol, EpubCapitol, ImaginiCapitol, VideoCapitol
    from service_dependencies import get_cache
    from services.chapter_access import can_access


public_catalog_router = APIRouter(prefix='/api/v1', tags=['Catalog public'])


class CapitolCatalogSchema(BaseModel):
    id: int
    numar_capitol: int
    titlu: str
    este_gratuit: bool
    cost_puncte: int


class CarteCatalogSchema(BaseModel):
    id: int
    titlu: str
    descriere: Optional[str]
    url_imagine_coperta: Optional[str]
    autor: Optional[str]
    categorii: list[str]
    capitole: list[CapitolCatalogSchema] = []


class ImagineCapitolSchema(BaseModel):
    id: int
    pozitie: int
    text_alternativ: str


class CapitolCitireSchema(BaseModel):
    id: int
    titlu: str
    numar_capitol: int
    continut: str
    format_continut: str
    imagini: list[ImagineCapitolSchema]
    are_ebook: bool
    are_video: bool
    are_epub: bool


def serialize_carte(carte, include_capitole: bool = False) -> CarteCatalogSchema:
    capitole = []
    if include_capitole:
        capitole = [
            CapitolCatalogSchema(
                id=capitol.id,
                numar_capitol=capitol.numar_capitol,
                titlu=capitol.titlu,
                este_gratuit=bool(capitol.este_gratuit),
                cost_puncte=capitol.cost_puncte or 0,
            )
            for capitol in sorted(
                (
                    capitol for capitol in carte.capitole
                    if capitol.stare == 'publicat' and not capitol.este_sters
                ),
                key=lambda capitol: capitol.numar_capitol,
            )
        ]
    return CarteCatalogSchema(
        id=carte.id,
        titlu=carte.titlu,
        descriere=carte.descriere,
        url_imagine_coperta=carte.url_imagine_coperta,
        autor=carte.utilizatori.nume_utilizator if carte.utilizatori else None,
        categorii=[categorie.nume for categorie in carte.categorii],
        capitole=capitole,
    )


def asigura_sesiune(request: Request, response: Response, db: Session):
    result = AccessSessionService(db).get_or_create_guest_session(request.cookies.get(ACCESS_COOKIE_NAME))
    if result.token_to_set:
        set_access_cookie(response, result.token_to_set)
    return result.session


@public_catalog_router.get('/carti', response_model=list[CarteCatalogSchema])
def get_carti_publice(db: Session = Depends(get_db), cache=Depends(get_cache)):
    return CatalogPublicService(db, cache).get_catalog_snapshot()


@public_catalog_router.get('/carti/{carte_id}', response_model=CarteCatalogSchema)
def get_carte_publica(carte_id: int, db: Session = Depends(get_db)):
    carte = CatalogPublicService(db).get_carte_publicata(carte_id)
    if not carte:
        raise HTTPException(status_code=404, detail='Cartea publicată nu a fost găsită.')
    return serialize_carte(carte, include_capitole=True)


@public_catalog_router.get('/capitole/{capitol_id}/citire', response_model=CapitolCitireSchema)
def citeste_capitol_gratuit(
    capitol_id: int,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    service = CatalogPublicService(db)
    capitol = service.get_capitol_publicat(capitol_id)
    if not capitol:
        raise HTTPException(status_code=404, detail='Capitolul publicat nu a fost găsit.')
    if not can_access(db, request, capitol, capitol.carti):
        raise HTTPException(status_code=403, detail='Autentifică-te și deblochează capitolul cu puncte.')
    sesiune = asigura_sesiune(request, response, db)
    service.inregistreaza_vizualizare(capitol, sesiune)
    images = db.query(ImaginiCapitol).filter(
        ImaginiCapitol.id_capitol == capitol.id,
    ).order_by(ImaginiCapitol.pozitie).all()
    return CapitolCitireSchema(
        id=capitol.id,
        titlu=capitol.titlu,
        numar_capitol=capitol.numar_capitol,
        continut=capitol.continut,
        format_continut=capitol.format_continut,
        imagini=[ImagineCapitolSchema(id=image.id, pozitie=image.pozitie,
                                      text_alternativ=image.text_alternativ) for image in images],
        are_ebook=db.query(EbookCapitol.id_capitol).filter(EbookCapitol.id_capitol == capitol.id).first() is not None,
        are_video=db.query(VideoCapitol.id_capitol).filter(VideoCapitol.id_capitol == capitol.id).first() is not None,
        are_epub=db.query(EpubCapitol.id_capitol).filter(EpubCapitol.id_capitol == capitol.id).first() is not None,
    )
