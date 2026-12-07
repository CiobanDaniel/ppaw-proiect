import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from pydantic import ValidationError

from backend.book_revisions_router import RevisionData
from backend.crud import AdminOperationError
from backend.services.book_revisions import BookRevisions


class BookRevisionTests(unittest.TestCase):
    def test_revision_payload_cannot_change_ownership(self):
        with self.assertRaises(ValidationError):
            RevisionData(versiune=1, titlu='Carte', capitole=[], id_autor=99)

    def test_new_chapter_key_must_be_uuid(self):
        with self.assertRaises(ValidationError):
            RevisionData(versiune=1, titlu='Carte', capitole=[{
                'id': None, 'cheie_noua': 'gresit', 'numar': 1,
                'titlu': 'Capitol', 'continut': 'Text', 'format_continut': 'text',
            }])

    def test_stale_edit_is_rejected(self):
        db = MagicMock()
        db.get.return_value = SimpleNamespace(continut_schita={'versiune': 3})
        with patch.object(BookRevisions, '_book', return_value=SimpleNamespace(id=1)):
            with self.assertRaises(AdminOperationError):
                BookRevisions(db).save(1, 1, {'versiune': 2})
        db.commit.assert_not_called()

    def test_publication_refuses_changed_public_version(self):
        db = MagicMock()
        db.get.return_value = SimpleNamespace(continut_schita={'versiune': 1}, versiune_baza={'titlu': 'Veche'})
        service = BookRevisions(db)
        with patch.object(service, '_book', return_value=SimpleNamespace(id=1)), patch.object(service, '_snapshot', return_value=({'titlu': 'Schimbată'}, [])):
            with self.assertRaises(AdminOperationError):
                service.publish(1, 1, 1)
        db.commit.assert_not_called()


if __name__ == '__main__':
    unittest.main()
