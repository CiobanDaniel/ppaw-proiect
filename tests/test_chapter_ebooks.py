import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException

from backend.chapter_ebooks import download_pdf, looks_like_pdf


class EbookTests(unittest.TestCase):
    def test_requires_pdf_header_and_end_marker(self):
        self.assertTrue(looks_like_pdf(b'%PDF-1.7\ncontent\n%%EOF'))
        self.assertFalse(looks_like_pdf(b'<html>%%EOF'))
        self.assertFalse(looks_like_pdf(b'%PDF-1.7\ntruncated'))

    @patch('backend.services.chapter_access.AccessSessionService')
    def test_guest_cannot_download_restricted_pdf(self, sessions):
        db = MagicMock()
        ebook = SimpleNamespace(date=b'%PDF-1.7\n%%EOF')
        chapter = SimpleNamespace(stare='publicat', este_gratuit=False)
        book = SimpleNamespace(stare='publicat', id_autor=1)
        db.query.return_value.join.return_value.join.return_value.filter.return_value.first.return_value = (ebook, chapter, book)
        sessions.return_value.get_active_session.return_value = None
        with self.assertRaises(HTTPException) as exc:
            download_pdf(1, SimpleNamespace(cookies={}), db)
        self.assertEqual(exc.exception.status_code, 404)

    def test_public_download_is_attachment_with_nosniff(self):
        db = MagicMock()
        ebook = SimpleNamespace(date=b'%PDF-1.7\n%%EOF')
        chapter = SimpleNamespace(stare='publicat', este_gratuit=True)
        book = SimpleNamespace(stare='publicat')
        db.query.return_value.join.return_value.join.return_value.filter.return_value.first.return_value = (ebook, chapter, book)
        response = download_pdf(1, SimpleNamespace(cookies={}), db)
        self.assertTrue(response.headers['content-disposition'].startswith('attachment;'))
        self.assertEqual(response.headers['x-content-type-options'], 'nosniff')
        preview = download_pdf(1, SimpleNamespace(cookies={}), db, vizualizare=True)
        self.assertTrue(preview.headers['content-disposition'].startswith('inline;'))
