"""Datele financiare afișate în dashboard-ul unui autor."""

from __future__ import annotations

from decimal import Decimal

try:
    from ..crud import AdminOperationError, commit_or_raise
    from ..models import CereriRetragere, ProfilAutor, Utilizatori
    from .revenue import RevenueService
except ImportError:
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
