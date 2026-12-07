"""Schițele creatorilor, legate exclusiv de contul autentificat."""

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

try:
    from ..crud import AdminOperationError
    from ..models import Carti, ProfilAutor, Utilizatori
except ImportError:
    from crud import AdminOperationError
    from models import Carti, ProfilAutor, Utilizatori


class CreatorStudio:
    def __init__(self, db):
        self.db = db

    def list_books(self, user_id):
        return self.db.query(Carti).filter(
            Carti.id_autor == user_id, Carti.este_sters.is_(False),
        ).order_by(Carti.id.desc()).all()

    def create_draft(self, user_id, title, description):
        title = title.strip()
        if not title:
            raise AdminOperationError('Titlul este obligatoriu.')
        # Serializarea după cont protejează crearea simultană a profilului.
        user = self.db.query(Utilizatori).filter(
            Utilizatori.id == user_id, Utilizatori.este_sters.is_(False),
            Utilizatori.stare_cont == 'activ',
        ).with_for_update().first()
        if not user:
            raise AdminOperationError('Contul nu mai este activ.')
        profile = self.db.get(ProfilAutor, user_id)
        if profile and profile.stare_creator == 'suspendat':
            raise AdminOperationError('Profilul de creator este suspendat.')
        if self.db.query(Carti).filter(
            Carti.id_autor == user_id, Carti.este_sters.is_(False),
            func.lower(Carti.titlu) == title.lower(),
        ).first():
            raise AdminOperationError('Ai deja o carte activă cu acest titlu.')
        if not profile:
            self.db.add(ProfilAutor(id_utilizator=user_id, stare_creator='nevalidat'))
        book = Carti(id_autor=user_id, titlu=title, descriere=description.strip(), stare='ciorna')
        self.db.add(book)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AdminOperationError('Schița nu a putut fi salvată. Verifică titlul.') from exc
        self.db.refresh(book)
        return book
