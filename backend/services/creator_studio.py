"""Schițele creatorilor, legate exclusiv de contul autentificat."""

from datetime import UTC, datetime
import logging

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

try:
    from ..crud import AdminOperationError
    from ..models import Capitole, Carti, EbookCapitol, EpubCapitol, ImaginiCapitol, ProfilAutor, Utilizatori, VideoCapitol
except ImportError:
    from crud import AdminOperationError
    from models import Capitole, Carti, EbookCapitol, EpubCapitol, ImaginiCapitol, ProfilAutor, Utilizatori, VideoCapitol


logger = logging.getLogger('uvicorn.error.ppaw.studio')


class CreatorStudio:
    def __init__(self, db):
        self.db = db

    def list_books(self, user_id):
        return self.db.query(Carti).filter(
            Carti.id_autor == user_id, Carti.este_sters.is_(False),
        ).order_by(Carti.id.desc()).all()

    def publish_draft(self, user_id, book_id):
        book = self.db.query(Carti).filter(
            Carti.id == book_id, Carti.id_autor == user_id,
            Carti.este_sters.is_(False), Carti.stare == 'ciorna',
        ).with_for_update().first()
        if not book:
            return None
        profile = self.db.query(ProfilAutor).filter(
            ProfilAutor.id_utilizator == user_id,
        ).with_for_update().first()
        if not profile or profile.stare_creator == 'suspendat':
            raise AdminOperationError('Profilul de creator nu permite publicarea.')
        chapters = self.db.query(Capitole).filter(
            Capitole.id_carte == book_id, Capitole.este_sters.is_(False),
        ).order_by(Capitole.id).with_for_update().all()
        if not chapters:
            raise AdminOperationError('Adaugă cel puțin un capitol înainte de publicare.')
        image_chapter_ids = {row[0] for row in self.db.query(ImaginiCapitol.id_capitol).filter(
            ImaginiCapitol.id_capitol.in_([chapter.id for chapter in chapters]),
        ).distinct().all()}
        ebook_chapter_ids = {row[0] for row in self.db.query(EbookCapitol.id_capitol).filter(
            EbookCapitol.id_capitol.in_([chapter.id for chapter in chapters]),
        ).all()}
        video_chapter_ids = {row[0] for row in self.db.query(VideoCapitol.id_capitol).filter(
            VideoCapitol.id_capitol.in_([chapter.id for chapter in chapters]),
        ).all()}
        epub_chapter_ids = {row[0] for row in self.db.query(EpubCapitol.id_capitol).filter(
            EpubCapitol.id_capitol.in_([chapter.id for chapter in chapters]),
        ).all()}
        if not book.titlu.strip() or any(
            not chapter.titlu.strip() or (not chapter.continut.strip() and chapter.id not in image_chapter_ids and chapter.id not in ebook_chapter_ids and chapter.id not in video_chapter_ids and chapter.id not in epub_chapter_ids)
            for chapter in chapters
        ):
            raise AdminOperationError('Cartea și capitolele trebuie să aibă titlu, iar fiecare capitol trebuie să conțină text, imagini, PDF, EPUB sau video.')
        now = datetime.now(UTC)
        book.stare = 'publicat'
        for chapter in chapters:
            chapter.stare = 'publicat'
        if profile.stare_creator != 'activ':
            profile.stare_creator = 'activ'
            profile.data_activarii = now
        profile.ultima_publicare_la = now
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AdminOperationError('Cartea nu a putut fi publicată.') from exc
        self.db.refresh(book)
        logger.info('Carte publicată id=%s autor_id=%s', book_id, user_id)
        return book

    def update_draft(self, user_id, book_id, title, description):
        title = title.strip()
        if not title:
            raise AdminOperationError('Titlul este obligatoriu.')
        profile = self.db.get(ProfilAutor, user_id)
        if not profile or profile.stare_creator == 'suspendat':
            raise AdminOperationError('Profilul de creator nu permite modificări.')
        book = self.db.query(Carti).filter(
            Carti.id == book_id, Carti.id_autor == user_id,
            Carti.este_sters.is_(False), Carti.stare == 'ciorna',
        ).with_for_update().first()
        if not book:
            return None
        book.titlu = title
        book.descriere = description.strip()
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AdminOperationError('Ai deja o carte activă cu acest titlu.') from exc
        self.db.refresh(book)
        return book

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
