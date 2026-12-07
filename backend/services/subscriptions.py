"""Abonamente demonstrative pe 30 de zile, fără plăți reale sau reînnoire."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal, ROUND_DOWN

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

try:
    from ..models import IstoricAbonamente, NiveleAbonament, Plati, TranzactiiPuncte, Utilizatori
except ImportError:
    from models import IstoricAbonamente, NiveleAbonament, Plati, TranzactiiPuncte, Utilizatori


def activate_subscription(db, user_id, level_id, expected_price, key):
    now = datetime.now(UTC)
    user = db.query(Utilizatori).filter(Utilizatori.id == user_id, Utilizatori.este_sters.is_(False),
                                        Utilizatori.stare_cont == 'activ').with_for_update().first()
    if not user:
        raise HTTPException(401, 'Contul nu mai este disponibil.')
    previous = db.query(IstoricAbonamente).filter(IstoricAbonamente.cheie_comanda == key).first()
    if previous:
        if previous.id_utilizator != user_id or previous.id_nivel != level_id:
            raise HTTPException(409, 'Identificatorul comenzii este deja folosit.')
        return {'id': previous.id, 'stare': previous.stare, 'puncte': user.puncte or 0, 'repetata': True}
    level = db.query(NiveleAbonament).filter(NiveleAbonament.id == level_id,
        NiveleAbonament.este_sters.is_(False)).with_for_update().first()
    if not level:
        raise HTTPException(404, 'Abonamentul nu este disponibil.')
    price = Decimal(level.pret_real)
    if price != expected_price or price < Decimal('0.10'):
        raise HTTPException(409, 'Prețul s-a schimbat sau nu este eligibil. Reîncarcă pagina.')
    credits = int((price * 10).to_integral_value(rounding=ROUND_DOWN))
    if credits > 2147483647 - (user.puncte or 0):
        raise HTTPException(409, 'Soldul de puncte ar depăși limita permisă.')
    active = db.query(IstoricAbonamente).filter(IstoricAbonamente.id_utilizator == user_id,
        IstoricAbonamente.stare == 'activ').with_for_update().first()
    if active and active.data_sfarsit > now:
        raise HTTPException(409, 'Ai deja un abonament activ. Așteaptă expirarea acestuia.')
    if active:
        active.stare = 'expirat'
        db.flush()
    payment = Plati(id_utilizator=user_id, suma_reala=price, moneda='RON', stare='finalizat', scop_plata='abonament')
    db.add(payment)
    try:
        db.flush()
        end = now + timedelta(days=30)
        subscription = IstoricAbonamente(id_utilizator=user_id, id_nivel=level_id, id_plata=payment.id,
            data_inceput=now, data_sfarsit=end, stare='activ', cheie_comanda=key)
        user.id_nivel_curent = level_id; user.expira_pro_la = end; user.puncte = (user.puncte or 0) + credits
        db.add(subscription)
        db.add(TranzactiiPuncte(id_utilizator=user_id, valoare=credits, tip_tranzactie='adaugare',
            motiv='Puncte abonament simulat', tip_referinta='plata', id_referinta=payment.id))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, 'Abonamentul nu a putut fi înregistrat; încearcă din nou.') from exc
    return {'id': subscription.id, 'stare': subscription.stare, 'puncte': user.puncte, 'repetata': False}
