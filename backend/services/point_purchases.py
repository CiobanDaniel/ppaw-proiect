"""Achiziții demonstrative de puncte; nu există procesare de bani reali."""

from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

try:
    from ..models import ComandaSimulata, Plati, TranzactiiPuncte, Utilizatori
except ImportError:
    from models import ComandaSimulata, Plati, TranzactiiPuncte, Utilizatori

PACKAGES = {100: Decimal('10.00'), 500: Decimal('50.00')}
MAX_POINTS = 2147483647


def purchase_points(db, user_id, points, key):
    price = PACKAGES.get(points)
    if price is None:
        raise HTTPException(422, 'Pachetul de puncte nu există.')
    user = db.query(Utilizatori).filter(Utilizatori.id == user_id, Utilizatori.este_sters.is_(False),
                                        Utilizatori.stare_cont == 'activ').with_for_update().first()
    if not user:
        raise HTTPException(401, 'Contul nu mai este disponibil.')
    previous = db.get(ComandaSimulata, key)
    if previous:
        if previous.id_utilizator != user_id or previous.puncte != points:
            raise HTTPException(409, 'Identificatorul comenzii este deja folosit.')
        payment = db.get(Plati, previous.id_plata)
        return {'id_plata': payment.id, 'stare': payment.stare, 'puncte': user.puncte or 0, 'repetata': True}
    if (user.puncte or 0) > MAX_POINTS - points:
        raise HTTPException(409, 'Soldul de puncte ar depăși limita permisă.')
    payment = Plati(id_utilizator=user_id, suma_reala=price, moneda='RON', stare='finalizat', scop_plata='achizitie_puncte')
    db.add(payment)
    try:
        db.flush()
        user.puncte = (user.puncte or 0) + points
        db.add(TranzactiiPuncte(id_utilizator=user_id, valoare=points, tip_tranzactie='adaugare',
                                motiv='Achiziție simulată de puncte', tip_referinta='plata', id_referinta=payment.id))
        db.add(ComandaSimulata(cheie=key, id_utilizator=user_id, id_plata=payment.id, puncte=points))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, 'Comanda nu a putut fi înregistrată; încearcă din nou.') from exc
    return {'id_plata': payment.id, 'stare': payment.stare, 'puncte': user.puncte, 'repetata': False}
