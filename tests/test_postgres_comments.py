import os
import unittest
import uuid
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.catalog.comments import CommentData, add_comment, delete_comment, list_comments
from backend.crud import DATABASE_URL
from backend.models import Utilizatori
from backend.services.creator_studio import CreatorStudio
from backend.services.studio_chapters import StudioChapters


@unittest.skipUnless(os.getenv('PPAW_TEST_POSTGRES') == '1', 'Test PostgreSQL opțional')
class CommentWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(DATABASE_URL, connect_args={'connect_timeout': 3})
        self.connection = self.engine.connect(); self.transaction = self.connection.begin()
        self.db = Session(bind=self.connection, join_transaction_mode='create_savepoint', autoflush=False)

    def tearDown(self):
        self.db.close(); self.transaction.rollback(); self.connection.close(); self.engine.dispose()

    def test_comments_are_moderatable_and_cannot_be_deleted_by_another_user(self):
        marker = uuid.uuid4().hex[:16]
        author = Utilizatori(nume_utilizator='author_' + marker, email='a' + marker + '@example.test',
                             parola_hash='placeholder', rol='cititor', stare_cont='activ')
        reader = Utilizatori(nume_utilizator='reader_' + marker, email='r' + marker + '@example.test',
                             parola_hash='placeholder', rol='cititor', stare_cont='activ')
        self.db.add_all([author, reader]); self.db.flush()
        studio = CreatorStudio(self.db); book = studio.create_draft(author.id, 'Carte ' + marker, '')
        chapter = StudioChapters(self.db).save(author.id, book.id, 1, 'Capitol', 'Text')
        studio.publish_draft(author.id, book.id)
        request = SimpleNamespace(cookies={})
        result = add_comment(chapter.id, CommentData(continut='  Salut  '), request, reader, self.db)
        self.assertEqual(list_comments(chapter.id, request, self.db)[0]['continut'], 'Salut')
        with self.assertRaises(HTTPException):
            delete_comment(chapter.id, result['id'], author, self.db)
        delete_comment(chapter.id, result['id'], reader, self.db)
        self.assertEqual(list_comments(chapter.id, request, self.db), [])
        chapter.este_gratuit = False; chapter.cost_puncte = 10; self.db.commit()
        with patch('backend.services.chapter_access.AccessSessionService') as access:
            access.return_value.get_active_session.return_value = None
            with self.assertRaises(HTTPException):
                list_comments(chapter.id, request, self.db)
