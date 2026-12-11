"""Biblioteca personală pentru cărțile publicate."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..models import BibliotecaUtilizator, Carti, Utilizatori
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from models import BibliotecaUtilizator, Carti, Utilizatori

router = APIRouter(prefix='/api/cont/biblioteca', tags=['Bibliotecă'], dependencies=[Depends(same_origin)])


@router.get('')
def get_library(user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    rows = db.query(Carti, BibliotecaUtilizator.data_adaugarii).join(
        BibliotecaUtilizator, BibliotecaUtilizator.id_carte == Carti.id,
    ).filter(BibliotecaUtilizator.id_utilizator == user.id,
             Carti.este_sters.is_(False), Carti.stare == 'publicat').order_by(
        BibliotecaUtilizator.data_adaugarii.desc(), Carti.id.desc()).all()
    return [{'id': book.id, 'titlu': book.titlu, 'data_adaugarii': added} for book, added in rows]


@router.post('/{book_id}')
def add_book(book_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    book = db.query(Carti).filter(Carti.id == book_id, Carti.este_sters.is_(False),
                                 Carti.stare == 'publicat').with_for_update().first()
    if not book:
        raise HTTPException(404, 'Cartea nu este disponibilă.')
    statement = insert(BibliotecaUtilizator).values(id_utilizator=user.id, id_carte=book_id).on_conflict_do_nothing()
    db.execute(statement)
    db.commit()
    return {'mesaj': 'Cartea este în biblioteca ta.'}


@router.post('/{book_id}/eliminare')
def remove_book(book_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    db.query(BibliotecaUtilizator).filter(BibliotecaUtilizator.id_utilizator == user.id,
        BibliotecaUtilizator.id_carte == book_id).delete(synchronize_session=False)
    db.commit()
    return {'mesaj': 'Cartea a fost eliminată din bibliotecă.'}
