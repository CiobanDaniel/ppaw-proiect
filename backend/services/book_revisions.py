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
        existing_items = [item for item in incoming if item.get('id') is not None]
        new_items = [item for item in incoming if item.get('id') is None]
        if len(existing_items) != len(existing) or {item['id'] for item in existing_items} != set(existing):
            raise AdminOperationError('Lista capitolelor nu corespunde reviziei inițiale.')
        new_keys = [item.get('cheie_noua') for item in new_items]
        if any(not key for key in new_keys) or len(set(new_keys)) != len(new_keys):
            raise AdminOperationError('Capitolele noi trebuie să aibă identificatori diferiți.')
        if any(item.get('numar') is None for item in new_items):
            raise AdminOperationError('Fiecare capitol nou are nevoie de un număr.')
        title = payload['titlu'].strip()
        if not title:
            raise AdminOperationError('Titlul cărții este obligatoriu.')
        updated_chapters = []
        previous = {chapter['id']: chapter for chapter in revision.continut_schita['capitole'] if chapter.get('id') is not None}
        for item in incoming:
            original = existing[item['id']] if item.get('id') is not None else {
                'id': None, 'cheie_noua': item['cheie_noua'], 'numar': item['numar'],
                'stare': 'publicat', 'este_gratuit': True, 'cost_puncte': 0, 'imagini': [],
            }
            chapter_title = item['titlu'].strip()
            available_images = {image['id']: image for image in original['imagini']}
            image_ids = item.get('imagini_ids')
            if image_ids is None:
                image_ids = [image['id'] for image in sorted(
                    previous.get(item.get('id'), original)['imagini'], key=lambda image: image['pozitie'],
                )]
            if len(image_ids) != len(set(image_ids)) or not set(image_ids).issubset(available_images):
                raise AdminOperationError('Lista imaginilor conține identificatori invalizi sau repetați.')
            ordered_images = [{**available_images[image_id], 'pozitie': index}
                              for index, image_id in enumerate(image_ids, 1)]
            valid_images = set(image_ids)
            if not chapter_title or (not item['continut'].strip() and not valid_images):
                raise AdminOperationError('Fiecare capitol are nevoie de titlu și de text sau imagini.')
            if not referenced_image_ids(item['continut'], item['format_continut']).issubset(valid_images):
                raise AdminOperationError('Textul conține o imagine care nu aparține capitolului.')
            updated_chapters.append({**original, 'titlu': chapter_title, 'continut': item['continut'],
                                     'format_continut': item['format_continut'], 'imagini': ordered_images})
        numbers = [chapter['numar'] for chapter in updated_chapters]
        titles = [chapter['titlu'].lower() for chapter in updated_chapters]
        if len(set(numbers)) != len(numbers) or len(set(titles)) != len(titles):
            raise AdminOperationError('Numerele și titlurile capitolelor trebuie să fie unice în aceeași carte.')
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
        drafts = {item['id']: item for item in draft['capitole'] if item['id'] is not None}
        for chapter in chapters:
            item = drafts[chapter.id]
            chapter.titlu = item['titlu']
            chapter.continut = item['continut']
            chapter.format_continut = item['format_continut']
            images = self.db.query(ImaginiCapitol).filter(
                ImaginiCapitol.id_capitol == chapter.id,
            ).with_for_update().all()
            wanted_ids = [image['id'] for image in item['imagini']]
            by_id = {image.id: image for image in images}
            for image in images:
                if image.id not in wanted_ids:
                    self.db.delete(image)
            self.db.flush()
            offset = max((image.pozitie for image in images), default=0) + len(wanted_ids)
            for index, image_id in enumerate(wanted_ids, 1):
                by_id[image_id].pozitie = offset + index
            self.db.flush()
            for index, image_id in enumerate(wanted_ids, 1):
                by_id[image_id].pozitie = index
        for item in draft['capitole']:
            if item['id'] is None:
                self.db.add(Capitole(id_carte=book.id, numar_capitol=item['numar'], titlu=item['titlu'],
                                     continut=item['continut'], format_continut=item['format_continut'],
                                     stare='publicat', este_gratuit=True, cost_puncte=0))
        profile = self.db.get(ProfilAutor, user_id)
        profile.ultima_publicare_la = datetime.now(UTC)
        self.db.delete(revision)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AdminOperationError('Revizia nu a putut fi publicată; verifică unicitatea titlurilor.') from exc
        return book
