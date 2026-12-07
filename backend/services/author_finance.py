"""Datele financiare afișate în dashboard-ul unui autor."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

try:
    from ..authorization import get_active_admin
    from ..crud import AdminOperationError, commit_or_raise
    from ..models import CereriRetragere, ProfilAutor, Utilizatori
    from .revenue import RevenueService
except ImportError:
    from authorization import get_active_admin
    from crud import AdminOperationError, commit_or_raise
    from models import CereriRetragere, ProfilAutor, Utilizatori
    from services.revenue import RevenueService


class AuthorFinanceService:
    def __init__(self, db):
        self.db = db
        self.revenue = RevenueService(db)

    def get_authors(self):
        return self.db.query(Utilizatori).join(
            ProfilAutor, ProfilAutor.id_utilizator == Utilizatori.id,
        ).filter(
            Utilizatori.este_sters.is_(False),
            Utilizatori.stare_cont == 'activ',
            ProfilAutor.stare_creator.in_(['nevalidat', 'activ']),
        ).order_by(Utilizatori.nume_utilizator).all()

    def get_dashboard(self, author_id: int):
        if self.revenue.expire_pending_requests():
            commit_or_raise(self.db, 'Cererile expirate nu au putut fi actualizate.')
        result = self.db.query(Utilizatori, ProfilAutor).join(
            ProfilAutor, ProfilAutor.id_utilizator == Utilizatori.id,
        ).filter(
            Utilizatori.id == author_id,
            Utilizatori.este_sters.is_(False),
            Utilizatori.stare_cont == 'activ',
            ProfilAutor.stare_creator.in_(['nevalidat', 'activ']),
        ).first()
        if not result:
            return None
        author, profile = result
        requests = self.db.query(CereriRetragere).filter(
            CereriRetragere.id_autor == author_id,
        ).order_by(CereriRetragere.data_crearii.desc()).all()
        return author, profile, self.revenue.get_balance(author_id), requests

    def request_withdrawal(self, author_id: int, amount: Decimal):
        return self.revenue.create_withdrawal_request(author_id, amount)

    def request_verification(self, author_id: int) -> ProfilAutor:
        profile = self.db.get(ProfilAutor, author_id)
        if not profile or profile.stare_creator == 'suspendat':
            raise AdminOperationError('Profilul de creator nu poate solicita verificarea.')
        if profile.stare_verificare_retragere == 'verificat':
            raise AdminOperationError('Profilul este deja verificat pentru retrageri.')
        profile.stare_verificare_retragere = 'in_verificare'
        profile.data_solicitarii_verificarii = datetime.now(UTC)
        profile.id_admin_verificare = None
        profile.verificat_la = None
        profile.observatii_verificare = None
        commit_or_raise(self.db, 'Solicitarea de verificare nu a putut fi salvată.')
        return profile

    def resolve_verification(self, author_id: int, admin_id: int, decision: str, notes: str | None) -> ProfilAutor:
        if decision not in {'verificat', 'respins'}:
            raise AdminOperationError('Decizia de verificare nu este validă.')
        if not get_active_admin(self.db, admin_id):
            raise AdminOperationError('Administratorul care verifică profilul nu este valid.')
        profile = self.db.get(ProfilAutor, author_id)
        if not profile or profile.stare_verificare_retragere != 'in_verificare':
            raise AdminOperationError('Profilul nu are o verificare în așteptare.')
        profile.stare_verificare_retragere = decision
        profile.id_admin_verificare = admin_id
        profile.verificat_la = datetime.now(UTC) if decision == 'verificat' else None
        profile.observatii_verificare = notes.strip() if notes else None
        commit_or_raise(self.db, 'Decizia de verificare nu a putut fi salvată.')
        return profile
