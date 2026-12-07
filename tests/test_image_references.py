import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException

from backend.chapter_images import delete_image
from backend.crud import AdminOperationError
from backend.services.image_references import referenced_image_ids
from backend.services.studio_chapters import StudioChapters


class ImageReferenceTests(unittest.TestCase):
    def test_only_complete_markdown_lines_are_references(self):
        text = '[imagine:4]\ntext [imagine:5]\n[imagine:12]\n[imagine:0]'
        self.assertEqual(referenced_image_ids(text, 'markdown'), {4, 12})
        self.assertEqual(referenced_image_ids(text, 'text'), set())

    def test_foreign_image_reference_cannot_be_saved(self):
        db = MagicMock()
        db.get.return_value = SimpleNamespace(stare_creator='activ')
        with patch.object(StudioChapters, 'owned_draft', return_value=object()):
            db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = SimpleNamespace(id=7, format_continut='markdown')
            db.query.return_value.filter.return_value.all.return_value = []
            with self.assertRaises(AdminOperationError):
                StudioChapters(db).save(1, 2, 1, 'Titlu', '[imagine:999]', 7, 'markdown')
        db.commit.assert_not_called()

    @patch('backend.chapter_images.lock_editable_book')
    def test_referenced_image_cannot_be_deleted(self, _lock):
        db = MagicMock()
        image_query, chapter_query = MagicMock(), MagicMock()
        db.query.side_effect = [image_query, chapter_query]
        image_query.filter.return_value.with_for_update.return_value.first.return_value = SimpleNamespace(id=7)
        chapter_query.filter.return_value.first.return_value = SimpleNamespace(continut='[imagine:7]', format_continut='markdown')
        with self.assertRaises(HTTPException) as exc:
            delete_image(2, 7, SimpleNamespace(id=1), db)
        self.assertEqual(exc.exception.status_code, 409)
        db.delete.assert_not_called()


if __name__ == '__main__':
    unittest.main()
