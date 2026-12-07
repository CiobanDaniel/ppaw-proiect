import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from pydantic import ValidationError

from backend.crud import AdminOperationError
from backend.services.studio_chapters import StudioChapters
from backend.studio_chapters_router import ChapterData


class StudioChapterTests(unittest.TestCase):
    def test_request_rejects_author_and_invalid_number(self):
        with self.assertRaises(ValidationError):
            ChapterData(numar=1, titlu='Titlu', id_autor=9)
        with self.assertRaises(ValidationError):
            ChapterData(numar=0, titlu='Titlu')
        with self.assertRaises(ValidationError):
            ChapterData(numar=1, titlu='Titlu', format_continut='html')

    def test_existing_client_can_omit_format(self):
        self.assertIsNone(ChapterData(numar=1, titlu='Titlu').format_continut)

    def test_foreign_or_published_book_cannot_be_edited(self):
        db = MagicMock()
        db.get.return_value = SimpleNamespace(stare_creator='activ')
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = None
        self.assertIsNone(StudioChapters(db).save(1, 2, 1, 'Titlu', 'Text'))
        db.add.assert_not_called()
        db.commit.assert_not_called()

    def test_suspended_creator_cannot_edit(self):
        db = MagicMock()
        db.get.return_value = SimpleNamespace(stare_creator='suspendat')
        with self.assertRaises(AdminOperationError):
            StudioChapters(db).save(1, 2, 1, 'Titlu', '')
        db.commit.assert_not_called()


if __name__ == '__main__':
    unittest.main()
