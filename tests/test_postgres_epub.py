import asyncio
import io
import os
import unittest
import uuid
from types import SimpleNamespace

from fastapi import HTTPException, UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.chapter_epubs import download_epub, upload_epub
from backend.crud import DATABASE_URL
from backend.models import Utilizatori
from backend.services.book_revisions import BookRevisions
from backend.services.creator_studio import CreatorStudio
from backend.services.studio_chapters import StudioChapters
from tests.test_chapter_epubs import make_epub


@unittest.skipUnless(os.getenv('PPAW_TEST_POSTGRES') == '1', 'Test PostgreSQL opțional')
class EpubWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(DATABASE_URL, connect_args={'connect_timeout': 3})
        self.connection = self.engine.connect(); self.transaction = self.connection.begin()
        self.db = Session(bind=self.connection, join_transaction_mode='create_savepoint', autoflush=False)

    def tearDown(self):
        self.db.close(); self.transaction.rollback(); self.connection.close(); self.engine.dispose()

    def test_epub_only_publication_and_private_draft(self):
        marker = uuid.uuid4().hex[:16]
        user = Utilizatori(nume_utilizator='epub_' + marker, email=marker + '@example.test',
                           parola_hash='placeholder', rol='cititor', stare_cont='activ')
        self.db.add(user); self.db.flush()
        studio = CreatorStudio(self.db)
        book = studio.create_draft(user.id, 'EPUB ' + marker, '')
        chapter = StudioChapters(self.db).save(user.id, book.id, 1, 'Capitol', '')
        epub = make_epub()
        request = SimpleNamespace(headers={}, cookies={})
        asyncio.run(upload_epub(chapter.id, request, UploadFile(file=io.BytesIO(epub), filename='a.epub'), user, self.db))
        with self.assertRaises(HTTPException):
            download_epub(chapter.id, request, self.db)
        studio.publish_draft(user.id, book.id)
        response = download_epub(chapter.id, request, self.db)
        self.assertEqual(response.body, epub)
        self.assertTrue(response.headers['content-disposition'].startswith('attachment;'))
        revision = BookRevisions(self.db).open(user.id, book.id)
        BookRevisions(self.db).publish(user.id, book.id, revision['versiune'])
