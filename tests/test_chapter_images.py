import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException

from backend.chapter_images import ImageOrder, delete_image, get_image, image_type, reorder_images


class ImageTests(unittest.TestCase):
    def test_allowed_signatures_and_rejected_html(self):
        self.assertEqual(image_type(b'\x89PNG\r\n\x1a\nabc'), 'image/png')
        self.assertEqual(image_type(b'\xff\xd8\xffabc'), 'image/jpeg')
        self.assertEqual(image_type(b'RIFFxxxxWEBPabc'), 'image/webp')
        self.assertIsNone(image_type(b'<svg onload="alert(1)">'))

    @patch('backend.services.chapter_access.AccessSessionService')
    def test_guest_cannot_read_private_image(self, sessions):
        db = MagicMock()
        image = SimpleNamespace(date=b'x', tip_mime='image/png')
        chapter = SimpleNamespace(stare='ciorna', este_gratuit=True)
        book = SimpleNamespace(stare='ciorna', id_autor=1)
        db.query.return_value.join.return_value.join.return_value.filter.return_value.first.return_value = (image, chapter, book)
        sessions.return_value.get_active_session.return_value = None
        with self.assertRaises(HTTPException) as exc:
            get_image(1, SimpleNamespace(cookies={}), db)
        self.assertEqual(exc.exception.status_code, 404)

    @patch('backend.chapter_images.lock_editable_book')
    def test_reorder_rejects_stale_or_duplicate_ids(self, lock):
        db = MagicMock()
        db.query.return_value.filter.return_value.order_by.return_value.with_for_update.return_value.all.return_value = [
            SimpleNamespace(id=1, pozitie=1), SimpleNamespace(id=2, pozitie=2),
        ]
        with self.assertRaises(HTTPException) as exc:
            reorder_images(10, ImageOrder(ids=[1, 1]), SimpleNamespace(id=4), db)
        self.assertEqual(exc.exception.status_code, 409)
        db.commit.assert_not_called()
        lock.assert_called_once_with(db, 4, 10)

    @patch('backend.chapter_images.lock_editable_book')
    def test_reorder_uses_two_stages_and_saves_requested_order(self, lock):
        db = MagicMock()
        first = SimpleNamespace(id=1, pozitie=1, text_alternativ='a')
        second = SimpleNamespace(id=2, pozitie=2, text_alternativ='b')
        db.query.return_value.filter.return_value.order_by.return_value.with_for_update.return_value.all.return_value = [first, second]
        result = reorder_images(10, ImageOrder(ids=[2, 1]), SimpleNamespace(id=4), db)
        self.assertEqual([(item['id'], item['pozitie']) for item in result], [(2, 1), (1, 2)])
        db.flush.assert_called_once()
        db.commit.assert_called_once()
        lock.assert_called_once()

    @patch('backend.chapter_images.lock_editable_book')
    def test_delete_missing_image_does_not_commit(self, lock):
        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = None
        with self.assertRaises(HTTPException) as exc:
            delete_image(10, 5, SimpleNamespace(id=4), db)
        self.assertEqual(exc.exception.status_code, 404)
        db.commit.assert_not_called()
        lock.assert_called_once()


if __name__ == '__main__':
    unittest.main()
