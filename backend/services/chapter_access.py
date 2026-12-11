"""Reguli comune pentru acces și deblocări cu puncte."""

from fastapi import HTTPException

try:
    from ..access_sessions import ACCESS_COOKIE_NAME, AccessSessionService
    from ..models import Capitole, Carti, DeblocariCapitole, TranzactiiPuncte, Utilizatori
    from .point_revenue import add_unlock_revenue, unlock_amounts
except ImportError:
    from access_sessions import ACCESS_COOKIE_NAME, AccessSessionService
    from models import Capitole, Carti, DeblocariCapitole, TranzactiiPuncte, Utilizatori
    from services.point_revenue import add_unlock_revenue, unlock_amounts


def can_access(db, request, chapter, book):
    public = book.stare == 'publicat' and chapter.stare == 'publicat'
    if public and chapter.este_gratuit:
        return True
    session = AccessSessionService(db).get_active_session(request.cookies.get(ACCESS_COOKIE_NAME))
    if not session or not session.id_utilizator:
        return False
    user = db.query(Utilizatori).filter(Utilizatori.id == session.id_utilizator,
        Utilizatori.este_sters.is_(False), Utilizatori.stare_cont == 'activ').first()
    if not user:
        return False
    if book.id_autor == user.id:
        return True
    if not public:
        return False
    return db.query(DeblocariCapitole.id).filter(DeblocariCapitole.id_utilizator == user.id,
        DeblocariCapitole.id_capitol == chapter.id).first() is not None


def unlock_chapter(db, user_id, chapter_id, expected_cost):
    user = db.query(Utilizatori).filter(Utilizatori.id == user_id, Utilizatori.este_sters.is_(False),
        Utilizatori.stare_cont == 'activ').with_for_update().first()
    if not user:
        raise HTTPException(401, 'Contul nu mai este disponibil.')
    chapter_book = db.query(Capitole.id_carte).filter(Capitole.id == chapter_id).first()
    book = db.query(Carti).filter(Carti.id == chapter_book[0], Carti.este_sters.is_(False),
        Carti.stare == 'publicat').with_for_update().first() if chapter_book else None
    chapter = db.query(Capitole).filter(Capitole.id == chapter_id, Capitole.id_carte == book.id,
        Capitole.este_sters.is_(False), Capitole.stare == 'publicat').with_for_update().first() if book else None
    if not chapter:
        raise HTTPException(404, 'Capitolul nu este disponibil.')
    if chapter.este_gratuit or book.id_autor == user.id:
        return {'deblocat': True, 'deja_disponibil': True, 'puncte': user.puncte or 0}
    existing = db.query(DeblocariCapitole.id).filter(DeblocariCapitole.id_utilizator == user.id,
        DeblocariCapitole.id_capitol == chapter.id).first()
    if existing:
        return {'deblocat': True, 'deja_disponibil': True, 'puncte': user.puncte or 0}
    cost = chapter.cost_puncte or 0
    if book.id_autor is None:
        raise HTTPException(409, 'Capitolul nu are un autor asociat pentru această achiziție.')
    if cost <= 0 or cost != expected_cost:
        raise HTTPException(409, 'Prețul capitolului s-a schimbat sau este invalid. Reîncarcă pagina.')
    if (user.puncte or 0) < cost:
        raise HTTPException(409, 'Nu ai suficiente puncte pentru acest capitol.')
    unlock_amounts(cost)
    user.puncte -= cost
    db.add(DeblocariCapitole(id_utilizator=user.id, id_capitol=chapter.id))
    debit = TranzactiiPuncte(id_utilizator=user.id, valoare=-cost, tip_tranzactie='retragere',
        motiv='Deblocare capitol', tip_referinta='capitol', id_referinta=chapter.id)
    db.add(debit)
    db.flush()
    add_unlock_revenue(db, book.id_autor, debit, cost)
    db.commit()
    return {'deblocat': True, 'deja_disponibil': False, 'puncte': user.puncte}
