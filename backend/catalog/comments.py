"""Comentarii pentru capitolele accesibile cititorului."""

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..services.catalog import CatalogPublicService
    from ..models import Comentarii, Utilizatori
    from ..services.chapter_access import can_access
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from services.catalog import CatalogPublicService
    from models import Comentarii, Utilizatori
    from services.chapter_access import can_access

router = APIRouter(prefix='/api/v1/capitole', tags=['Comentarii'], dependencies=[Depends(same_origin)])


class CommentData(BaseModel):
    model_config = ConfigDict(extra='forbid')
    continut: str = Field(min_length=1, max_length=2000)


def accessible_chapter(db, request, chapter_id):
    chapter = CatalogPublicService(db).get_capitol_publicat(chapter_id)
    if not chapter:
        raise HTTPException(404, 'Capitolul nu este disponibil.')
    if not can_access(db, request, chapter, chapter.carti):
        raise HTTPException(403, 'Nu ai acces la acest capitol.')
    return chapter


@router.get('/{chapter_id}/comentarii')
def list_comments(chapter_id: int, request: Request, db: Session = Depends(get_db)):
    accessible_chapter(db, request, chapter_id)
    rows = db.query(Comentarii, Utilizatori.nume_utilizator).join(
        Utilizatori, Utilizatori.id == Comentarii.id_utilizator,
    ).filter(Comentarii.id_capitol == chapter_id, Comentarii.este_sters.is_(False),
             Utilizatori.este_sters.is_(False)).order_by(Comentarii.id.desc()).limit(100).all()
    return [{'id': item.id, 'id_utilizator': item.id_utilizator, 'autor': name, 'continut': item.continut, 'data_crearii': item.data_crearii}
            for item, name in rows]


@router.post('/{chapter_id}/comentarii', status_code=201)
def add_comment(chapter_id: int, payload: CommentData, request: Request,
                user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    accessible_chapter(db, request, chapter_id)
    content = payload.continut.strip()
    if not content:
        raise HTTPException(422, 'Comentariul nu poate fi gol.')
    comment = Comentarii(id_capitol=chapter_id, id_utilizator=user.id, continut=content)
    db.add(comment); db.commit(); db.refresh(comment)
    return {'id': comment.id, 'autor': user.nume_utilizator, 'continut': comment.continut, 'data_crearii': comment.data_crearii}


@router.post('/{chapter_id}/comentarii/{comment_id}/stergere')
def delete_comment(chapter_id: int, comment_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    comment = db.query(Comentarii).filter(Comentarii.id == comment_id, Comentarii.id_capitol == chapter_id,
        Comentarii.id_utilizator == user.id, Comentarii.este_sters.is_(False)).with_for_update().first()
    if not comment:
        raise HTTPException(404, 'Comentariul nu a fost găsit.')
    comment.este_sters = True; db.commit()
    return {'mesaj': 'Comentariul a fost eliminat.'}
