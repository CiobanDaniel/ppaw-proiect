"""Politica demonstrativă pentru deblocări și rambursări în puncte."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException

try:
    from ..models import DeblocariCapitole, RambursareCapitol, TranzactiiPuncte, Utilizatori, VenituriAutori
except ImportError:
    from models import DeblocariCapitole, RambursareCapitol, TranzactiiPuncte, Utilizatori, VenituriAutori

POINT_VALUE = Decimal('0.10')
PLATFORM_SHARE = Decimal('0.20')
MAX_REVENUE = Decimal('99999999.99')


def unlock_amounts(points):
    gross = Decimal(points) * POINT_VALUE
    if gross > MAX_REVENUE:
        raise HTTPException(409, 'Prețul capitolului depășește limita simulării.')
    commission = (gross * PLATFORM_SHARE).quantize(Decimal('0.01'))
    return gross, commission


def add_unlock_revenue(db, author_id, debit, points):
    gross, commission = unlock_amounts(points)
    if author_id is not None:
        db.add(VenituriAutori(id_autor=author_id, id_tranzactie_puncte=debit.id,
            suma_castigata=gross - commission, comision_platforma=commission,
            devine_disponibil_la=datetime.now(UTC) + timedelta(days=30)))


def refund_chapter(db, user_id, chapter_id):
    user = db.query(Utilizatori).filter(Utilizatori.id == user_id, Utilizatori.este_sters.is_(False),
        Utilizatori.stare_cont == 'activ').with_for_update().first()
    if not user:
        raise HTTPException(401, 'Contul nu mai este disponibil.')
    unlock = db.query(DeblocariCapitole).filter(DeblocariCapitole.id_utilizator == user_id,
        DeblocariCapitole.id_capitol == chapter_id).with_for_update().first()
    if not unlock:
        raise HTTPException(404, 'Nu există o deblocare care poate fi rambursată.')
    debit = db.query(TranzactiiPuncte).filter(TranzactiiPuncte.id_utilizator == user_id,
        TranzactiiPuncte.tip_referinta == 'capitol', TranzactiiPuncte.id_referinta == chapter_id,
        TranzactiiPuncte.valoare < 0).order_by(TranzactiiPuncte.id.desc()).with_for_update().first()
    revenue = db.query(VenituriAutori).filter(VenituriAutori.id_tranzactie_puncte == debit.id).with_for_update().first() if debit else None
    now = datetime.now(UTC)
    if not debit or not revenue or revenue.este_anulat or revenue.devine_disponibil_la <= now or db.get(RambursareCapitol, debit.id):
        raise HTTPException(409, 'Deblocarea nu poate fi rambursată sau termenul de 30 de zile a expirat.')
    points = -debit.valoare
    if (user.puncte or 0) > 2147483647 - points:
        raise HTTPException(409, 'Soldul de puncte ar depăși limita permisă.')
    user.puncte = (user.puncte or 0) + points
    revenue.este_anulat = True; revenue.data_anularii = now
    db.delete(unlock)
    db.add(RambursareCapitol(id_tranzactie=debit.id, data_rambursarii=now))
    db.add(TranzactiiPuncte(id_utilizator=user_id, valoare=points, tip_tranzactie='adaugare',
        motiv='Rambursare capitol', tip_referinta='rambursare_capitol', id_referinta=debit.id))
    db.commit()
    return {'puncte': user.puncte, 'rambursat': True}
