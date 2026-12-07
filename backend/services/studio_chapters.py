"""Administrarea capitolelor private ale unei schițe proprii."""

from sqlalchemy.exc import IntegrityError

try:
    from ..crud import AdminOperationError
    from ..models import Capitole, Carti, ProfilAutor
except ImportError:
    from crud import AdminOperationError
    from models import Capitole, Carti, ProfilAutor


class StudioChapters:
    def __init__(self, db):
        self.db = db

    def owned_draft(self, user_id, book_id, lock=False):
        query = self.db.query(Carti).filter(
            Carti.id == book_id, Carti.id_autor == user_id,
            Carti.este_sters.is_(False), Carti.stare == 'ciorna',
        )
        return (query.with_for_update() if lock else query).first()

    def list_chapters(self, user_id, book_id):
        if not self.owned_draft(user_id, book_id):
            return None
        return self.db.query(Capitole).filter(
            Capitole.id_carte == book_id, Capitole.este_sters.is_(False),
        ).order_by(Capitole.numar_capitol).all()

    def save(self, user_id, book_id, number, title, content, chapter_id=None, content_format=None):
        profile = self.db.get(ProfilAutor, user_id)
        if not profile or profile.stare_creator == 'suspendat':
            raise AdminOperationError('Profilul de creator nu permite modificări.')
        if not title.strip() or number < 1:
            raise AdminOperationError('Numărul și titlul capitolului sunt obligatorii.')
        if not self.owned_draft(user_id, book_id, lock=True):
            return None
        if chapter_id is None:
            chapter = Capitole(id_carte=book_id, stare='ciorna', este_gratuit=True, cost_puncte=0)
            self.db.add(chapter)
        else:
            chapter = self.db.query(Capitole).filter(
                Capitole.id == chapter_id, Capitole.id_carte == book_id,
                Capitole.este_sters.is_(False), Capitole.stare == 'ciorna',
            ).with_for_update().first()
            if not chapter:
                return None
        chapter.numar_capitol = number
        chapter.titlu = title.strip()
        chapter.continut = content
        if content_format is not None:
            chapter.format_continut = content_format
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AdminOperationError('Există deja un capitol activ cu acest număr sau titlu.') from exc
        self.db.refresh(chapter)
        return chapter
