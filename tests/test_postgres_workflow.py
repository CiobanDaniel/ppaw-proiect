"""Test opțional PostgreSQL: modificările sunt anulate la final."""

import os
import unittest
import uuid

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from backend.chapter_images import ImageOrder, reorder_images
from backend.crud import DATABASE_URL
from backend.models import ImaginiCapitol, Utilizatori
from backend.services.creator_studio import CreatorStudio
from backend.services.studio_chapters import StudioChapters


@unittest.skipUnless(os.getenv('PPAW_TEST_POSTGRES') == '1', 'Test PostgreSQL opțional')
class PostgreSQLWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(DATABASE_URL, connect_args={'connect_timeout': 3})
        self.connection = self.engine.connect()
        self.transaction = self.connection.begin()
        self.db = Session(bind=self.connection, join_transaction_mode='create_savepoint', autoflush=False)

    def tearDown(self):
        self.db.close()
        self.transaction.rollback()
        self.connection.close()
        self.engine.dispose()

    def test_create_edit_reorder_publish(self):
        marker = uuid.uuid4().hex[:16]
        user = Utilizatori(nume_utilizator='test_' + marker, email=marker + '@example.test',
                           parola_hash='placeholder', rol='cititor', stare_cont='activ')
        self.db.add(user)
        self.db.flush()
        studio = CreatorStudio(self.db)
        book = studio.create_draft(user.id, 'Carte ' + marker, 'Descriere')
        chapter = StudioChapters(self.db).save(user.id, book.id, 1, 'Capitol', 'Text', content_format='markdown')
        first = ImaginiCapitol(id_capitol=chapter.id, pozitie=1, tip_mime='image/png', date=b'first', text_alternativ='Prima')
        second = ImaginiCapitol(id_capitol=chapter.id, pozitie=2, tip_mime='image/png', date=b'second', text_alternativ='A doua')
        self.db.add_all([first, second])
        self.db.flush()
        result = reorder_images(chapter.id, ImageOrder(ids=[second.id, first.id]), user, self.db)
        self.assertEqual([item['id'] for item in result], [second.id, first.id])
        StudioChapters(self.db).save(user.id, book.id, 1, 'Capitol', f'Text\n[imagine:{second.id}]', chapter.id, 'markdown')
        published = studio.publish_draft(user.id, book.id)
        self.assertEqual(published.stare, 'publicat')
        self.assertEqual(self.db.execute(text('select stare from capitole where id = :id'), {'id': chapter.id}).scalar_one(), 'publicat')


if __name__ == '__main__':
    unittest.main()
