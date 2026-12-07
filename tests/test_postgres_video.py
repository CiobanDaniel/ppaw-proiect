import asyncio
import io
import os
import unittest
import uuid
from types import SimpleNamespace

from fastapi import HTTPException, UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.chapter_videos import stream_video, upload_video
from backend.crud import DATABASE_URL
from backend.models import Utilizatori
from backend.services.book_revisions import BookRevisions
from backend.services.creator_studio import CreatorStudio
from backend.services.studio_chapters import StudioChapters


@unittest.skipUnless(os.getenv('PPAW_TEST_POSTGRES') == '1', 'Test PostgreSQL opțional')
class VideoWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(DATABASE_URL, connect_args={'connect_timeout': 3})
        self.connection = self.engine.connect(); self.transaction = self.connection.begin()
        self.db = Session(bind=self.connection, join_transaction_mode='create_savepoint', autoflush=False)

    def tearDown(self):
        self.db.close(); self.transaction.rollback(); self.connection.close(); self.engine.dispose()

    def test_video_only_publication_and_ranges(self):
        marker = uuid.uuid4().hex[:16]
        user = Utilizatori(nume_utilizator='test_' + marker, email=marker + '@example.test',
                           parola_hash='placeholder', rol='cititor', stare_cont='activ')
        self.db.add(user); self.db.flush()
        studio = CreatorStudio(self.db)
        book = studio.create_draft(user.id, 'Video ' + marker, '')
        chapter = StudioChapters(self.db).save(user.id, book.id, 1, 'Capitol', '')
        video = b'\x00\x00\x00\x18ftypisom' + b'video-data'
        request = SimpleNamespace(headers={}, cookies={})
        asyncio.run(upload_video(chapter.id, request, UploadFile(file=io.BytesIO(video), filename='a.mp4'), user, self.db))
        with self.assertRaises(HTTPException):
            stream_video(chapter.id, request, self.db)
        studio.publish_draft(user.id, book.id)
        response = stream_video(chapter.id, SimpleNamespace(headers={'range': 'bytes=2-8'}, cookies={}), self.db)
        self.assertEqual(response.status_code, 206)
        self.assertEqual(response.body, video[2:9])
        self.assertEqual(response.headers['content-range'], f'bytes 2-8/{len(video)}')
        self.assertEqual(stream_video(chapter.id, request, self.db).body, video)
        revision = BookRevisions(self.db).open(user.id, book.id)
        BookRevisions(self.db).publish(user.id, book.id, revision['versiune'])
