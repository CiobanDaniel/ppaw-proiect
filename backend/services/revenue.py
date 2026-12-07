"""Reguli de maturizare și rezervare pentru veniturile autorilor."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Iterable

try:
    from ..crud import AdminOperationError, commit_or_raise
    from ..models import CereriRetragere, ProfilAutor, Utilizatori, VenituriAutori
except ImportError:
    from crud import AdminOperationError, commit_or_raise
    from models import CereriRetragere, ProfilAutor, Utilizatori, VenituriAutori


REVENUE_HOLD_DAYS = 30
WITHDRAWAL_RESERVATION_DAYS = 7
MINIMUM_WITHDRAWAL_AMOUNT = Decimal('50.00')
ZERO = Decimal('0.00')


@dataclass(frozen=True)
class AuthorBalance:
    in_asteptare: Decimal
    disponibil_brut: Decimal
    rezervat: Decimal
    platit: Decimal
    disponibil_pentru_retragere: Decimal


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def calculate_balance(venituri: Iterable, cereri: Iterable, now: datetime | None = None) -> AuthorBalance:
    """Calculează soldul fără efecte secundare, ușor de verificat prin teste."""
    now = now or datetime.now(UTC)
    in_asteptare = ZERO
    disponibil_brut = ZERO
    for venit in venituri:
        if venit.este_anulat:
            continue
        amount = Decimal(venit.suma_castigata)
        if _as_utc(venit.devine_disponibil_la) <= now:
            disponibil_brut += amount
        else:
            in_asteptare += amount

    rezervat = ZERO
    platit = ZERO
    for cerere in cereri:
        amount = Decimal(cerere.suma)
        if cerere.stare == 'aprobata':
            platit += amount
        elif cerere.stare == 'in_asteptare' and _as_utc(cerere.expira_la) > now:
            rezervat += amount

    disponibil = max(ZERO, disponibil_brut - rezervat - platit)
    return AuthorBalance(in_asteptare, disponibil_brut, rezervat, platit, disponibil)


class RevenueService:
    """Serviciu tranzacțional pentru venitul maturizat și cererile autorilor."""

    def __init__(self, db):
        self.db = db

    @staticmethod
    def now() -> datetime:
        return datetime.now(UTC)

    def get_balance(
        self, author_id: int, now: datetime | None = None, lock: bool = False,
        exclude_request_id: int | None = None,
    ) -> AuthorBalance:
        venituri = self.db.query(VenituriAutori).filter(
            VenituriAutori.id_autor == author_id,
        )
        cereri = self.db.query(CereriRetragere).filter(CereriRetragere.id_autor == author_id)
        if exclude_request_id is not None:
            cereri = cereri.filter(CereriRetragere.id != exclude_request_id)
        if lock:
            venituri = venituri.with_for_update()
            cereri = cereri.with_for_update()
        return calculate_balance(venituri.all(), cereri.all(), now)

    def expire_pending_requests(self, now: datetime | None = None) -> int:
        now = now or self.now()
        return self.db.query(CereriRetragere).filter(
            CereriRetragere.stare == 'in_asteptare',
            CereriRetragere.expira_la <= now,
        ).update({
            CereriRetragere.stare: 'expirata',
            CereriRetragere.data_procesarii: now,
            CereriRetragere.observatii_procesare: 'Rezervarea a expirat automat.',
        }, synchronize_session=False)

    def create_withdrawal_request(self, author_id: int, amount: Decimal, now: datetime | None = None) -> CereriRetragere:
        now = now or self.now()
        amount = Decimal(amount).quantize(Decimal('0.01'))
        if amount < MINIMUM_WITHDRAWAL_AMOUNT:
            raise AdminOperationError(f'Pragul minim de retragere este {MINIMUM_WITHDRAWAL_AMOUNT} RON.')

        author = self.db.query(Utilizatori).join(
            ProfilAutor, ProfilAutor.id_utilizator == Utilizatori.id,
        ).filter(
            Utilizatori.id == author_id,
            Utilizatori.este_sters.is_(False),
            Utilizatori.stare_cont == 'activ',
            ProfilAutor.stare_creator == 'activ',
            ProfilAutor.stare_verificare_retragere == 'verificat',
        ).with_for_update().first()
        if not author:
            raise AdminOperationError('Retragerea necesită un profil de creator activ și verificat.')

        self.expire_pending_requests(now)
        balance = self.get_balance(author_id, now, lock=True)
        if amount > balance.disponibil_pentru_retragere:
            raise AdminOperationError('Suma solicitată depășește venitul disponibil pentru retragere.')

        request = CereriRetragere(
            id_autor=author_id,
            suma=amount,
            expira_la=now + timedelta(days=WITHDRAWAL_RESERVATION_DAYS),
        )
        self.db.add(request)
        commit_or_raise(self.db, 'Cererea de retragere nu a putut fi salvată.')
        self.db.refresh(request)
        return request

    def record_revenue(
        self, author_id: int, amount: Decimal, commission: Decimal, payment_id: int | None = None,
        now: datetime | None = None,
    ) -> VenituriAutori:
        now = now or self.now()
        revenue = VenituriAutori(
            id_autor=author_id,
            id_plata_sursa=payment_id,
            suma_castigata=Decimal(amount).quantize(Decimal('0.01')),
            comision_platforma=Decimal(commission).quantize(Decimal('0.01')),
            devine_disponibil_la=now + timedelta(days=REVENUE_HOLD_DAYS),
        )
        self.db.add(revenue)
        commit_or_raise(self.db, 'Venitul autorului nu a putut fi înregistrat.')
        self.db.refresh(revenue)
        return revenue
