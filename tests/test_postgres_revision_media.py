import asyncio
import io
import os
import unittest
import uuid
from types import SimpleNamespace

from fastapi import HTTPException, UploadFile
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from backend.chapter_epubs import download_epub
from backend.chapter_videos import stream_video
from backend.crud import DATABASE_URL
from backend.models import Utilizatori
from backend.studio.revision_ebooks import EbookChange
from backend.studio.revision_media import read_media, remove_media, upload_media
from backend.services.book_revisions import BookRevisions
from backend.services.creator_studio import CreatorStudio
from backend.services.studio_chapters import StudioChapters
from tests.test_chapter_epubs import make_epub


@unittest.skipUnless(os.getenv('PPAW_TEST_POSTGRES') == '1', 'Test PostgreSQL opțional')
class RevisionMediaTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(DATABASE_URL, connect_args={'connect_timeout': 3})
        self.connection = self.engine.connect(); self.transaction = self.connection.begin()
        self.db = Session(bind=self.connection, join_transaction_mode='create_savepoint', autoflush=False)

    def tearDown(self):
        self.db.close(); self.transaction.rollback(); self.connection.close(); self.engine.dispose()

    def test_new_media_is_private_then_published_and_removable(self):
        marker = uuid.uuid4().hex[:16]
        user = Utilizatori(nume_utilizator='test_' + marker, email=marker + '@example.test',
                           parola_hash='placeholder', rol='cititor', stare_cont='activ')
        other = Utilizatori(nume_utilizator='other_' + marker, email='other' + marker + '@example.test',
                            parola_hash='placeholder', rol='cititor', stare_cont='activ')
        self.db.add_all([user, other]); self.db.flush()
        studio = CreatorStudio(self.db)
        book = studio.create_draft(user.id, 'Carte ' + marker, '')
        chapter = StudioChapters(self.db).save(user.id, book.id, 1, 'Capitol', 'Text')
        studio.publish_draft(user.id, book.id)
        service = BookRevisions(self.db)
        revision = service.open(user.id, book.id)
        request = SimpleNamespace(headers={}, cookies={})
        key = f'p:{chapter.id}'
        epub, video = make_epub(), b'\x00\x00\x00\x18ftypisomVIDEO'
        for kind, content in [('epub', epub), ('video', video)]:
            revision = asyncio.run(upload_media(book.id, kind, request, UploadFile(file=io.BytesIO(content), filename='file'),
                                                key, revision['versiune'], user, self.db))
            self.assertEqual(read_media(book.id, kind, key, request, user, self.db).body, content)
            with self.assertRaises(HTTPException):
                read_media(book.id, kind, key, request, other, self.db)
        with self.assertRaises(HTTPException):
            download_epub(chapter.id, request, self.db)
        service.publish(user.id, book.id, revision['versiune'])
        self.assertEqual(download_epub(chapter.id, request, self.db).body, epub)
        self.assertEqual(stream_video(chapter.id, request, self.db).body, video)
        revision = service.open(user.id, book.id)
        for kind in ('epub', 'video'):
            revision = remove_media(book.id, kind, EbookChange(capitol_cheie=key, versiune=revision['versiune']), user, self.db)
        service.publish(user.id, book.id, revision['versiune'])
        with self.assertRaises(HTTPException):
            download_epub(chapter.id, request, self.db)
        with self.assertRaises(HTTPException):
            stream_video(chapter.id, request, self.db)
        self.assertEqual(self.db.execute(text('select count(*) from media_revizii where id_carte = :id'), {'id': book.id}).scalar_one(), 0)
