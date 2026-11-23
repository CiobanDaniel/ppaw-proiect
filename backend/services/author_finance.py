"""Datele financiare afișate în dashboard-ul unui autor."""

from __future__ import annotations

from decimal import Decimal

try:
    from ..crud import AdminOperationError, commit_or_raise
    from ..models import CereriRetragere, Utilizatori
    from .revenue import RevenueService
except ImportError:
    from crud import AdminOperationError, commit_or_raise
    from models import CereriRetragere, Utilizatori
    from services.revenue import RevenueService


class AuthorFinanceService:
    def __init__(self, db):
        self.db = db
        self.revenue = RevenueService(db)

    def get_authors(self):
        return self.db.query(Utilizatori).filter(
            Utilizatori.rol == 'autor',
            Utilizatori.este_sters.is_(False),
            Utilizatori.stare_cont == 'activ',
        ).order_by(Utilizatori.nume_utilizator).all()

    def get_dashboard(self, author_id: int):
        if self.revenue.expire_pending_requests():
            commit_or_raise(self.db, 'Cererile expirate nu au putut fi actualizate.')
        author = self.db.query(Utilizatori).filter(
            Utilizatori.id == author_id,
            Utilizatori.rol == 'autor',
            Utilizatori.este_sters.is_(False),
            Utilizatori.stare_cont == 'activ',
        ).first()
        if not author:
            return None
        requests = self.db.query(CereriRetragere).filter(
            CereriRetragere.id_autor == author_id,
        ).order_by(CereriRetragere.data_crearii.desc()).all()
        return author, self.revenue.get_balance(author_id), requests

    def request_withdrawal(self, author_id: int, amount: Decimal):
        return self.revenue.create_withdrawal_request(author_id, amount)
