"""Revizii private și publicare atomică pentru cărți publicate."""

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError

try:
    from ..crud import AdminOperationError
    from ..models import Capitole, Carti, ImaginiCapitol, ProfilAutor, RevizieCarte
    from .image_references import referenced_image_ids
except ImportError:
    from crud import AdminOperationError
    from models import Capitole, Carti, ImaginiCapitol, ProfilAutor, RevizieCarte
    from services.image_references import referenced_image_ids


class BookRevisions:
    def __init__(self, db):
        self.db = db

    def _book(self, user_id, book_id):
        book = self.db.query(Carti).filter(
            Carti.id == book_id, Carti.id_autor == user_id,
            Carti.este_sters.is_(False), Carti.stare == 'publicat',
        ).with_for_update().first()
        if not book:
            return None
        profile = self.db.get(ProfilAutor, user_id)
        if not profile or profile.stare_creator == 'suspendat':
            raise AdminOperationError('Profilul de creator nu permite modificări.')
        return book

    def _snapshot(self, book):
        chapters = self.db.query(Capitole).filter(
            Capitole.id_carte == book.id, Capitole.este_sters.is_(False),
        ).order_by(Capitole.id).with_for_update().all()
        ids = [chapter.id for chapter in chapters]
        images = self.db.query(ImaginiCapitol).filter(
            ImaginiCapitol.id_capitol.in_(ids),
        ).order_by(ImaginiCapitol.id).all() if ids else []
        return {
            'titlu': book.titlu, 'descriere': book.descriere or '',
            'capitole': [{
                'id': chapter.id, 'numar': chapter.numar_capitol, 'titlu': chapter.titlu,
                'continut': chapter.continut, 'format_continut': chapter.format_continut,
                'stare': chapter.stare, 'este_gratuit': chapter.este_gratuit, 'cost_puncte': chapter.cost_puncte,
                'imagini': [{'id': image.id, 'pozitie': image.pozitie, 'text_alternativ': image.text_alternativ}
                            for image in images if image.id_capitol == chapter.id],
            } for chapter in chapters],
        }, chapters

    def open(self, user_id, book_id):
        book = self._book(user_id, book_id)
        if not book:
            return None
        revision = self.db.get(RevizieCarte, book.id)
        if not revision:
            snapshot, _ = self._snapshot(book)
            revision = RevizieCarte(id_carte=book.id, versiune_baza=snapshot,
                                    continut_schita={**snapshot, 'versiune': 1})
            self.db.add(revision)
            self.db.commit()
            self.db.refresh(revision)
        return revision.continut_schita

    def save(self, user_id, book_id, payload):
        book = self._book(user_id, book_id)
        if not book:
            return None
        revision = self.db.get(RevizieCarte, book.id, with_for_update=True)
        if not revision:
            raise AdminOperationError('Deschide mai întâi o revizie pentru această carte.')
        if payload['versiune'] != revision.continut_schita['versiune']:
            raise AdminOperationError('Revizia a fost modificată în altă sesiune. Redeschide-o înainte de salvare.')
        base = revision.versiune_baza
        existing = {chapter['id']: chapter for chapter in base['capitole']}
        incoming = payload['capitole']
        if len(incoming) != len(existing) or {item['id'] for item in incoming} != set(existing):
            raise AdminOperationError('Lista capitolelor nu corespunde reviziei inițiale.')
        title = payload['titlu'].strip()
        if not title:
            raise AdminOperationError('Titlul cărții este obligatoriu.')
        updated_chapters = []
        for item in incoming:
            original = existing[item['id']]
            chapter_title = item['titlu'].strip()
            valid_images = {image['id'] for image in original['imagini']}
            if not chapter_title or (not item['continut'].strip() and not valid_images):
                raise AdminOperationError('Fiecare capitol are nevoie de titlu și de text sau imagini.')
            if not referenced_image_ids(item['continut'], item['format_continut']).issubset(valid_images):
                raise AdminOperationError('Textul conține o imagine care nu aparține capitolului.')
            updated_chapters.append({**original, 'titlu': chapter_title, 'continut': item['continut'],
                                     'format_continut': item['format_continut']})
        revision.continut_schita = {'titlu': title, 'descriere': payload['descriere'].strip(),
                                    'capitole': updated_chapters, 'versiune': payload['versiune'] + 1}
        revision.data_actualizarii = datetime.now(UTC)
        self.db.commit()
        return revision.continut_schita

    def reset(self, user_id, book_id, expected_version):
        book = self._book(user_id, book_id)
        if not book:
            return None
        revision = self.db.get(RevizieCarte, book.id, with_for_update=True)
        if not revision or revision.continut_schita['versiune'] != expected_version:
            raise AdminOperationError('Revizia s-a schimbat. Redeschide-o înainte de resetare.')
        snapshot, _ = self._snapshot(book)
        revision.versiune_baza = snapshot
        revision.continut_schita = {**snapshot, 'versiune': expected_version + 1}
        revision.data_actualizarii = datetime.now(UTC)
        self.db.commit()
        return revision.continut_schita

    def publish(self, user_id, book_id, expected_version):
        book = self._book(user_id, book_id)
        if not book:
            return None
        revision = self.db.get(RevizieCarte, book.id, with_for_update=True)
        if not revision:
            raise AdminOperationError('Nu există o revizie salvată pentru această carte.')
        draft = revision.continut_schita
        if draft['versiune'] != expected_version:
            raise AdminOperationError('Revizia a fost modificată în altă sesiune. Redeschide-o înainte de publicare.')
        current, chapters = self._snapshot(book)
        if current != revision.versiune_baza:
            raise AdminOperationError('Versiunea publicată s-a schimbat între timp. Revizia nu poate fi publicată automat.')
        book.titlu = draft['titlu']
        book.descriere = draft['descriere']
        drafts = {item['id']: item for item in draft['capitole']}
        for chapter in chapters:
            item = drafts[chapter.id]
            chapter.titlu = item['titlu']
            chapter.continut = item['continut']
            chapter.format_continut = item['format_continut']
        profile = self.db.get(ProfilAutor, user_id)
        profile.ultima_publicare_la = datetime.now(UTC)
        self.db.delete(revision)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AdminOperationError('Revizia nu a putut fi publicată; verifică unicitatea titlurilor.') from exc
        return book
