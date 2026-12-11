"""Test opțional PostgreSQL: modificările sunt anulate la final."""

import os
import asyncio
import io
import unittest
import uuid
from types import SimpleNamespace

from fastapi import HTTPException, UploadFile

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from backend.chapter_images import ImageOrder, reorder_images
from backend.chapter_ebooks import download_pdf, upload_pdf
from backend.crud import DATABASE_URL, AdminOperationError
from backend.models import ImaginiCapitol, Utilizatori
from backend.studio.revision_images import read_revision_image, upload_revision_image
from backend.services.creator_studio import CreatorStudio
from backend.services.book_revisions import BookRevisions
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
        revisions = BookRevisions(self.db)
        revision = revisions.open(user.id, book.id)
        draft = {'versiune': revision['versiune'], 'titlu': 'Titlu revizuit', 'descriere': 'Nou',
                 'capitole': [{'id': chapter.id, 'titlu': 'Capitol revizuit', 'continut': 'Text revizuit', 'format_continut': 'text', 'imagini_ids': [first.id, second.id]},
                              {'id': None, 'cheie_noua': str(uuid.uuid4()), 'numar': 2, 'titlu': 'Capitol nou', 'continut': 'Text nou', 'format_continut': 'text'}]}
        invalid = {**draft, 'capitole': [draft['capitole'][0], {**draft['capitole'][1], 'numar': 1}]}
        with self.assertRaises(AdminOperationError):
            revisions.save(user.id, book.id, invalid)
        saved = revisions.save(user.id, book.id, draft)
        self.assertEqual(self.db.execute(text('select count(*) from imagini_capitol where id_capitol = :id'), {'id': chapter.id}).scalar_one(), 2)
        self.assertEqual(self.db.execute(text('select count(*) from capitole where id_carte = :id'), {'id': book.id}).scalar_one(), 1)
        self.assertEqual(self.db.execute(text('select titlu from carti where id = :id'), {'id': book.id}).scalar_one(), 'Carte ' + marker)
        self.assertEqual(self.db.execute(text('select continut from capitole where id = :id'), {'id': chapter.id}).scalar_one(), f'Text\n[imagine:{second.id}]')
        revisions.publish(user.id, book.id, saved['versiune'])
        self.assertEqual(self.db.execute(text('select titlu from carti where id = :id'), {'id': book.id}).scalar_one(), 'Titlu revizuit')
        self.assertEqual(self.db.execute(text('select continut from capitole where id = :id'), {'id': chapter.id}).scalar_one(), 'Text revizuit')
        order = self.db.execute(text('select id from imagini_capitol where id_capitol = :id order by pozitie'), {'id': chapter.id}).scalars().all()
        self.assertEqual(order, [first.id, second.id])
        self.assertEqual(self.db.execute(text('select stare from capitole where id_carte = :id and numar_capitol = 2'), {'id': book.id}).scalar_one(), 'publicat')
        later = revisions.open(user.id, book.id)
        removal = {'versiune': later['versiune'], 'titlu': later['titlu'], 'descriere': later['descriere'],
                   'capitole': [{'id': item['id'], 'titlu': item['titlu'], 'continut': item['continut'],
                                 'format_continut': item['format_continut'],
                                 'imagini_ids': [first.id] if item['id'] == chapter.id else []}
                                for item in later['capitole']]}
        saved_removal = revisions.save(user.id, book.id, removal)
        self.assertEqual(self.db.execute(text('select count(*) from imagini_capitol where id_capitol = :id'), {'id': chapter.id}).scalar_one(), 2)
        revisions.publish(user.id, book.id, saved_removal['versiune'])
        self.assertEqual(self.db.execute(text('select id from imagini_capitol where id_capitol = :id'), {'id': chapter.id}).scalar_one(), first.id)
        later = revisions.open(user.id, book.id)
        self.db.execute(text('update carti set descriere = :description where id = :id'),
                        {'description': 'Schimbare externă', 'id': book.id})
        self.db.expire_all()
        with self.assertRaises(AdminOperationError):
            revisions.publish(user.id, book.id, later['versiune'])
        self.assertEqual(self.db.execute(text('select descriere from carti where id = :id'), {'id': book.id}).scalar_one(), 'Schimbare externă')

    def test_revision_image_is_private_then_published_for_new_chapter(self):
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
        key = str(uuid.uuid4())
        payload = {'versiune': revision['versiune'], 'titlu': revision['titlu'], 'descriere': '', 'capitole': [
            {'id': chapter.id, 'titlu': chapter.titlu, 'continut': chapter.continut, 'format_continut': 'text'},
            {'id': None, 'cheie_noua': key, 'numar': 2, 'titlu': 'Capitol nou', 'continut': '', 'format_continut': 'markdown'},
        ]}
        saved = service.save(user.id, book.id, payload)
        with self.assertRaises(AdminOperationError):
            service.publish(user.id, book.id, saved['versiune'])
        png = b'\x89PNG\r\n\x1a\nimage'
        result = asyncio.run(upload_revision_image(
            book.id, SimpleNamespace(headers={}), UploadFile(file=io.BytesIO(png), filename='test.png'),
            f'n:{key}', saved['versiune'], 'Descriere', user, self.db,
        ))
        image_id = result['capitole'][1]['imagini'][0]['id']
        self.assertEqual(read_revision_image(image_id, user, self.db).body, png)
        with self.assertRaises(HTTPException):
            read_revision_image(image_id, other, self.db)
        payload['versiune'] = result['versiune']
        payload['capitole'][1]['continut'] = f'[imagine-noua:{image_id}]'
        payload['capitole'][1]['imagini_chei'] = [f'r:{image_id}']
        saved = service.save(user.id, book.id, payload)
        service.publish(user.id, book.id, saved['versiune'])
        new_chapter = self.db.execute(text('select id, continut from capitole where id_carte = :id and numar_capitol = 2'), {'id': book.id}).one()
        public_image = self.db.execute(text('select id, date from imagini_capitol where id_capitol = :id'), {'id': new_chapter.id}).one()
        self.assertEqual(new_chapter.continut, f'[imagine:{public_image.id}]')
        self.assertEqual(bytes(public_image.date), png)
        self.assertEqual(self.db.execute(text('select count(*) from imagini_revizii where id_carte = :id'), {'id': book.id}).scalar_one(), 0)

    def test_pdf_is_private_before_publication_and_conflict_is_detected(self):
        marker = uuid.uuid4().hex[:16]
        user = Utilizatori(nume_utilizator='test_' + marker, email=marker + '@example.test',
                           parola_hash='placeholder', rol='cititor', stare_cont='activ')
        self.db.add(user); self.db.flush()
        studio = CreatorStudio(self.db)
        book = studio.create_draft(user.id, 'PDF ' + marker, '')
        chapter = StudioChapters(self.db).save(user.id, book.id, 1, 'Ebook', '')
        pdf = b'%PDF-1.7\ncontent-a\n%%EOF'
        asyncio.run(upload_pdf(chapter.id, SimpleNamespace(headers={}),
                              UploadFile(file=io.BytesIO(pdf), filename='ebook.pdf'), user, self.db))
        self.assertEqual(self.db.execute(text('select dimensiune from ebookuri_capitole where id_capitol = :id'), {'id': chapter.id}).scalar_one(), len(pdf))
        studio.publish_draft(user.id, book.id)
        response = download_pdf(chapter.id, SimpleNamespace(cookies={}), self.db)
        self.assertEqual(response.body, pdf)
        service = BookRevisions(self.db)
        revision = service.open(user.id, book.id)
        self.db.execute(text('update ebookuri_capitole set date = :data where id_capitol = :id'),
                        {'data': b'%PDF-1.7\ncontent-b\n%%EOF', 'id': chapter.id})
        self.db.expire_all()
        with self.assertRaises(AdminOperationError):
            service.publish(user.id, book.id, revision['versiune'])


if __name__ == '__main__':
    unittest.main()
