"""Transfer atomic al fișierelor private către capitolele publicate."""

try:
    from ..crud import AdminOperationError
    from ..models import EpubCapitol, MediaRevizie, VideoCapitol
except ImportError:
    from crud import AdminOperationError
    from models import EpubCapitol, MediaRevizie, VideoCapitol


def publish_media(db, book_id, chapter, item):
    key = f"p:{item['id']}" if item['id'] is not None else f"n:{item['cheie_noua']}"
    for kind, model in (('epub', EpubCapitol), ('video', VideoCapitol)):
        metadata = item.get(kind)
        existing = db.get(model, chapter.id)
        if metadata and metadata.get('sursa') == 'revizie':
            staged = db.get(MediaRevizie, (book_id, key, kind))
            if not staged:
                raise AdminOperationError('Un fișier din revizie nu mai este disponibil.')
            if existing:
                existing.date, existing.dimensiune = staged.date, staged.dimensiune
            else:
                db.add(model(id_capitol=chapter.id, date=staged.date, dimensiune=staged.dimensiune))
        elif not metadata and existing:
            db.delete(existing)
