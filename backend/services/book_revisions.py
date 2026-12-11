"""Revizii private și publicare atomică pentru cărți publicate."""

from datetime import UTC, datetime
import hashlib
import logging

from sqlalchemy.exc import IntegrityError

try:
    from ..crud import AdminOperationError
    from ..models import Capitole, Carti, EbookCapitol, EbookRevizie, EpubCapitol, ImaginiCapitol, ImagineRevizie, MediaRevizie, ProfilAutor, RevizieCarte, VideoCapitol
    from .image_references import REVISION_IMAGE_REFERENCE, referenced_image_ids, revision_image_ids
    from .revision_media import publish_media
except ImportError:
    from crud import AdminOperationError
    from models import Capitole, Carti, EbookCapitol, EbookRevizie, EpubCapitol, ImaginiCapitol, ImagineRevizie, MediaRevizie, ProfilAutor, RevizieCarte, VideoCapitol
    from services.image_references import REVISION_IMAGE_REFERENCE, referenced_image_ids, revision_image_ids
    from services.revision_media import publish_media


logger = logging.getLogger('uvicorn.error.ppaw.revisions')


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
        ebooks = self.db.query(EbookCapitol).filter(EbookCapitol.id_capitol.in_(ids)).all() if ids else []
        ebooks_by_chapter = {ebook.id_capitol: {'dimensiune': ebook.dimensiune,
                            'sha256': hashlib.sha256(ebook.date).hexdigest()} for ebook in ebooks}
        videos = self.db.query(VideoCapitol).filter(VideoCapitol.id_capitol.in_(ids)).all() if ids else []
        videos_by_chapter = {video.id_capitol: {'dimensiune': video.dimensiune,
                            'sha256': hashlib.sha256(video.date).hexdigest()} for video in videos}
        epubs = self.db.query(EpubCapitol).filter(EpubCapitol.id_capitol.in_(ids)).all() if ids else []
        epubs_by_chapter = {epub.id_capitol: {'dimensiune': epub.dimensiune,
                            'sha256': hashlib.sha256(epub.date).hexdigest()} for epub in epubs}
        return {
            'titlu': book.titlu, 'descriere': book.descriere or '',
            'capitole': [{
                'id': chapter.id, 'numar': chapter.numar_capitol, 'titlu': chapter.titlu,
                'continut': chapter.continut, 'format_continut': chapter.format_continut,
                'stare': chapter.stare, 'este_gratuit': chapter.este_gratuit, 'cost_puncte': chapter.cost_puncte,
                'ebook': ebooks_by_chapter.get(chapter.id),
                'video': videos_by_chapter.get(chapter.id),
                'epub': epubs_by_chapter.get(chapter.id),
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
        staged = self.db.query(ImagineRevizie).filter(ImagineRevizie.id_carte == book.id).all()
        staged_by_id = {image.id: image for image in staged}
        used_staged_ids = set()
        used_ebook_keys = set()
        used_media_keys = set()
        for item in incoming:
            original = existing[item['id']] if item.get('id') is not None else {
                'id': None, 'cheie_noua': item['cheie_noua'], 'numar': item['numar'],
                'stare': 'publicat', 'este_gratuit': True, 'cost_puncte': 0, 'imagini': [],
            }
            chapter_title = item['titlu'].strip()
            target_key = f"p:{item['id']}" if item.get('id') is not None else f"n:{item['cheie_noua']}"
            current_chapter = next((chapter for chapter in revision.continut_schita['capitole']
                                    if (chapter.get('id') == item.get('id') and item.get('id') is not None)
                                    or (item.get('id') is None and chapter.get('cheie_noua') == item.get('cheie_noua'))), original)
            ebook = current_chapter.get('ebook')
            video = current_chapter.get('video')
            epub = current_chapter.get('epub')
            for kind, media in (('video', video), ('epub', epub)):
                if media and media.get('sursa') == 'revizie':
                    used_media_keys.add((target_key, kind))
            if ebook and ebook.get('sursa') == 'revizie':
                used_ebook_keys.add(target_key)
            available_images = {f"p:{image['id']}": image for image in original['imagini']}
            available_images.update({f'r:{image.id}': {'id': image.id, 'sursa': 'revizie', 'text_alternativ': image.text_alternativ}
                                     for image in staged if image.capitol_cheie == target_key})
            image_ids = item.get('imagini_ids')
            image_keys = item.get('imagini_chei')
            if image_keys is None:
                if image_ids is not None:
                    image_keys = [f'p:{image_id}' for image_id in image_ids]
                else:
                    current_chapter = next((chapter for chapter in revision.continut_schita['capitole']
                                            if (chapter.get('id') == item.get('id') and item.get('id') is not None)
                                            or (item.get('id') is None and chapter.get('cheie_noua') == item.get('cheie_noua'))), original)
                    image_keys = [f"{'r' if image.get('sursa') == 'revizie' else 'p'}:{image['id']}"
                                  for image in sorted(current_chapter['imagini'], key=lambda image: image['pozitie'])]
            if len(image_keys) > 30 or len(image_keys) != len(set(image_keys)) or not set(image_keys).issubset(available_images):
                raise AdminOperationError('Lista imaginilor conține identificatori invalizi sau repetați.')
            ordered_images = [{**available_images[key], 'pozitie': index} for index, key in enumerate(image_keys, 1)]
            valid_images = {image['id'] for image in ordered_images if image.get('sursa') != 'revizie'}
            staged_ids = {image['id'] for image in ordered_images if image.get('sursa') == 'revizie'}
            used_staged_ids.update(staged_ids)
            if not chapter_title or (item.get('id') is not None and not item['continut'].strip() and not ordered_images and not ebook and not video and not epub):
                raise AdminOperationError('Capitolul are nevoie de titlu și de text, imagini, PDF, EPUB sau video.')
            if not referenced_image_ids(item['continut'], item['format_continut']).issubset(valid_images) or not revision_image_ids(item['continut'], item['format_continut']).issubset(staged_ids):
                raise AdminOperationError('Textul conține o imagine care nu aparține capitolului.')
            updated_chapters.append({**original, 'ebook': ebook, 'video': video, 'epub': epub, 'titlu': chapter_title, 'continut': item['continut'],
                                     'format_continut': item['format_continut'], 'imagini': ordered_images})
        numbers = [chapter['numar'] for chapter in updated_chapters]
        titles = [chapter['titlu'].lower() for chapter in updated_chapters]
        if len(set(numbers)) != len(numbers) or len(set(titles)) != len(titles):
            raise AdminOperationError('Numerele și titlurile capitolelor trebuie să fie unice în aceeași carte.')
        for image in staged:
            if image.id not in used_staged_ids:
                self.db.delete(image)
        for ebook in self.db.query(EbookRevizie).filter(EbookRevizie.id_carte == book.id).all():
            if ebook.capitol_cheie not in used_ebook_keys:
                self.db.delete(ebook)
        for media in self.db.query(MediaRevizie).filter(MediaRevizie.id_carte == book.id).all():
            if (media.capitol_cheie, media.tip) not in used_media_keys:
                self.db.delete(media)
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
        self.db.query(ImagineRevizie).filter(ImagineRevizie.id_carte == book.id).delete(synchronize_session=False)
        self.db.query(EbookRevizie).filter(EbookRevizie.id_carte == book.id).delete(synchronize_session=False)
        self.db.query(MediaRevizie).filter(MediaRevizie.id_carte == book.id).delete(synchronize_session=False)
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
        if any(not item['continut'].strip() and not item['imagini'] and not item.get('ebook') and not item.get('video') and not item.get('epub') for item in draft['capitole']):
            raise AdminOperationError('Adaugă text, imagini, PDF, EPUB sau video în fiecare capitol înainte de publicare.')
        current, chapters = self._snapshot(book)
        base = revision.versiune_baza
        # Reviziile existente dinaintea funcției PDF nu aveau acest câmp.
        comparable_base = {**base, 'capitole': [
            {'ebook': None, 'video': None, 'epub': None, **chapter} for chapter in base['capitole']
        ]}
        if current != comparable_base:
            raise AdminOperationError('Versiunea publicată s-a schimbat între timp. Revizia nu poate fi publicată automat.')
        book.titlu = draft['titlu']
        book.descriere = draft['descriere']
        staged = {image.id: image for image in self.db.query(ImagineRevizie).filter(
            ImagineRevizie.id_carte == book.id,
        ).all()}
        drafts = {item['id']: item for item in draft['capitole'] if item['id'] is not None}
        for chapter in chapters:
            item = drafts[chapter.id]
            chapter.titlu = item['titlu']
            chapter.format_continut = item['format_continut']
            chapter.continut = self._publish_images(chapter, item, staged)
            self._publish_ebook(book.id, chapter, item)
            publish_media(self.db, book.id, chapter, item)
        for item in draft['capitole']:
            if item['id'] is None:
                chapter = Capitole(id_carte=book.id, numar_capitol=item['numar'], titlu=item['titlu'],
                                   continut=item['continut'], format_continut=item['format_continut'],
                                   stare='publicat', este_gratuit=True, cost_puncte=0)
                self.db.add(chapter)
                self.db.flush()
                chapter.continut = self._publish_images(chapter, item, staged)
                self._publish_ebook(book.id, chapter, item)
                publish_media(self.db, book.id, chapter, item)
        profile = self.db.get(ProfilAutor, user_id)
        profile.ultima_publicare_la = datetime.now(UTC)
        self.db.delete(revision)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AdminOperationError('Revizia nu a putut fi publicată; verifică unicitatea titlurilor.') from exc
        logger.info('Revizie publicată carte_id=%s autor_id=%s', book_id, user_id)
        return book

    def _publish_ebook(self, book_id, chapter, item):
        metadata = item.get('ebook')
        existing = self.db.get(EbookCapitol, chapter.id)
        if metadata and metadata.get('sursa') == 'revizie':
            key = f"p:{item['id']}" if item['id'] is not None else f"n:{item['cheie_noua']}"
            staged = self.db.get(EbookRevizie, (book_id, key))
            if not staged:
                raise AdminOperationError('PDF-ul din revizie nu mai este disponibil.')
            if existing:
                existing.date, existing.dimensiune = staged.date, staged.dimensiune
            else:
                self.db.add(EbookCapitol(id_capitol=chapter.id, date=staged.date, dimensiune=staged.dimensiune))
        elif not metadata and existing:
            self.db.delete(existing)

    def _publish_images(self, chapter, item, staged):
        images = self.db.query(ImaginiCapitol).filter(
            ImaginiCapitol.id_capitol == chapter.id,
        ).with_for_update().all()
        wanted = [image['id'] for image in item['imagini'] if image.get('sursa') != 'revizie']
        by_id = {image.id: image for image in images}
        for image in images:
            if image.id not in wanted:
                self.db.delete(image)
        self.db.flush()
        offset = max((image.pozitie for image in images), default=0) + len(item['imagini'])
        for index, metadata in enumerate(item['imagini'], 1):
            if metadata.get('sursa') != 'revizie':
                by_id[metadata['id']].pozitie = offset + index
        self.db.flush()
        for index, metadata in enumerate(item['imagini'], 1):
            if metadata.get('sursa') != 'revizie':
                by_id[metadata['id']].pozitie = index
        self.db.flush()
        replacements = {}
        target_key = f"p:{item['id']}" if item['id'] is not None else f"n:{item['cheie_noua']}"
        for index, metadata in enumerate(item['imagini'], 1):
            if metadata.get('sursa') == 'revizie':
                source = staged.get(metadata['id'])
                if not source or source.capitol_cheie != target_key:
                    raise AdminOperationError('O imagine din revizie nu mai este disponibilă.')
                image = ImaginiCapitol(id_capitol=chapter.id, pozitie=index, tip_mime=source.tip_mime,
                                       date=source.date, text_alternativ=source.text_alternativ)
                self.db.add(image)
                self.db.flush()
                replacements[source.id] = image.id
        def replace(match):
            image_id = int(match.group(1))
            if image_id not in replacements:
                raise AdminOperationError('O imagine menționată în text nu mai este disponibilă.')
            return f'[imagine:{replacements[image_id]}]'
        return REVISION_IMAGE_REFERENCE.sub(replace, item['continut']) if item['format_continut'] == 'markdown' else item['continut']
