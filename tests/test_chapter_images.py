import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException

from backend.chapter_images import get_image, image_type


class ImageTests(unittest.TestCase):
    def test_allowed_signatures_and_rejected_html(self):
        self.assertEqual(image_type(b'\x89PNG\r\n\x1a\nabc'), 'image/png')
        self.assertEqual(image_type(b'\xff\xd8\xffabc'), 'image/jpeg')
        self.assertEqual(image_type(b'RIFFxxxxWEBPabc'), 'image/webp')
        self.assertIsNone(image_type(b'<svg onload="alert(1)">'))

    @patch('backend.chapter_images.AccessSessionService')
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


if __name__ == '__main__':
    unittest.main()
