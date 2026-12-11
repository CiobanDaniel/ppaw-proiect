import os
import unittest
import uuid

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.crud import DATABASE_URL
from backend.catalog.library import add_book, get_library, remove_book
from backend.models import BibliotecaUtilizator, Utilizatori
from backend.services.creator_studio import CreatorStudio
from backend.services.studio_chapters import StudioChapters


@unittest.skipUnless(os.getenv('PPAW_TEST_POSTGRES') == '1', 'Test PostgreSQL opțional')
class LibraryWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(DATABASE_URL, connect_args={'connect_timeout': 3})
        self.connection = self.engine.connect(); self.transaction = self.connection.begin()
        self.db = Session(bind=self.connection, join_transaction_mode='create_savepoint', autoflush=False)

    def tearDown(self):
        self.db.close(); self.transaction.rollback(); self.connection.close(); self.engine.dispose()

    def test_library_is_private_idempotent_and_requires_publication(self):
        marker = uuid.uuid4().hex[:16]
        author = Utilizatori(nume_utilizator='author_' + marker, email='a' + marker + '@example.test',
                             parola_hash='placeholder', rol='cititor', stare_cont='activ')
        reader = Utilizatori(nume_utilizator='reader_' + marker, email='r' + marker + '@example.test',
                             parola_hash='placeholder', rol='cititor', stare_cont='activ')
        self.db.add_all([author, reader]); self.db.flush()
        studio = CreatorStudio(self.db)
        book = studio.create_draft(author.id, 'Carte ' + marker, '')
        StudioChapters(self.db).save(author.id, book.id, 1, 'Capitol', 'Text')
        with self.assertRaises(HTTPException):
            add_book(book.id, reader, self.db)
        studio.publish_draft(author.id, book.id)
        add_book(book.id, reader, self.db); add_book(book.id, reader, self.db)
        self.assertEqual(self.db.query(BibliotecaUtilizator).filter_by(id_utilizator=reader.id, id_carte=book.id).count(), 1)
        self.assertEqual(get_library(reader, self.db)[0]['id'], book.id)
        self.assertEqual(get_library(author, self.db), [])
        remove_book(book.id, reader, self.db); remove_book(book.id, reader, self.db)
        self.assertEqual(get_library(reader, self.db), [])
