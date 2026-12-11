"""Flux PostgreSQL opțional, într-o tranzacție anulată la final."""
import asyncio
import io
import os
import unittest
import uuid
from types import SimpleNamespace

from fastapi import HTTPException, UploadFile
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from backend.chapter_ebooks import download_pdf, upload_pdf
from backend.crud import DATABASE_URL
from backend.models import Utilizatori
from backend.studio.revision_ebooks import EbookChange, download_revision_pdf, remove_revision_pdf, upload_revision_pdf
from backend.services.book_revisions import BookRevisions
from backend.services.creator_studio import CreatorStudio
from backend.services.studio_chapters import StudioChapters


@unittest.skipUnless(os.getenv('PPAW_TEST_POSTGRES') == '1', 'Test PostgreSQL opțional')
class RevisionEbookWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(DATABASE_URL, connect_args={'connect_timeout': 3})
        self.connection = self.engine.connect()
        self.transaction = self.connection.begin()
        self.db = Session(bind=self.connection, join_transaction_mode='create_savepoint', autoflush=False)

    def tearDown(self):
        self.db.close(); self.transaction.rollback(); self.connection.close(); self.engine.dispose()

    def test_replace_publish_remove_and_reset(self):
        marker = uuid.uuid4().hex[:16]
        user = Utilizatori(nume_utilizator='test_' + marker, email=marker + '@example.test',
                           parola_hash='placeholder', rol='cititor', stare_cont='activ')
        other = Utilizatori(nume_utilizator='other_' + marker, email='other' + marker + '@example.test',
                            parola_hash='placeholder', rol='cititor', stare_cont='activ')
        self.db.add_all([user, other]); self.db.flush()
        studio = CreatorStudio(self.db)
        book = studio.create_draft(user.id, 'Carte ' + marker, '')
        chapter = StudioChapters(self.db).save(user.id, book.id, 1, 'Capitol', '')
        old_pdf, new_pdf = b'%PDF-1.7\nold\n%%EOF', b'%PDF-1.7\nnew\n%%EOF'
        upload = lambda data: UploadFile(file=io.BytesIO(data), filename='ebook.pdf')
        request = SimpleNamespace(headers={}, cookies={})
        asyncio.run(upload_pdf(chapter.id, request, upload(old_pdf), user, self.db))
        studio.publish_draft(user.id, book.id)
        revisions = BookRevisions(self.db)
        draft = revisions.open(user.id, book.id)
        key = f'p:{chapter.id}'
        updated = asyncio.run(upload_revision_pdf(book.id, request, upload(new_pdf), key, draft['versiune'], user, self.db))
        self.assertEqual(download_pdf(chapter.id, request, self.db).body, old_pdf)
        self.assertEqual(download_revision_pdf(book.id, key, user, self.db).body, new_pdf)
        with self.assertRaises(HTTPException):
            download_revision_pdf(book.id, key, other, self.db)
        with self.assertRaises(HTTPException):
            asyncio.run(upload_revision_pdf(book.id, request, upload(new_pdf), key, draft['versiune'], user, self.db))
        payload = {'versiune': updated['versiune'], 'titlu': updated['titlu'], 'descriere': '', 'capitole': [
            {'id': chapter.id, 'titlu': 'Capitol', 'continut': '', 'format_continut': 'text'}]}
        saved = revisions.save(user.id, book.id, payload)
        revisions.publish(user.id, book.id, saved['versiune'])
        self.assertEqual(download_pdf(chapter.id, request, self.db).body, new_pdf)
        draft = revisions.open(user.id, book.id)
        changed = remove_revision_pdf(book.id, EbookChange(capitol_cheie=key, versiune=draft['versiune']), user, self.db)
        self.assertEqual(download_pdf(chapter.id, request, self.db).body, new_pdf)
        payload['versiune'] = changed['versiune']; payload['capitole'][0]['continut'] = 'Text'
        saved = revisions.save(user.id, book.id, payload)
        revisions.publish(user.id, book.id, saved['versiune'])
        with self.assertRaises(HTTPException):
            download_pdf(chapter.id, request, self.db)
        draft = revisions.open(user.id, book.id)
        changed = asyncio.run(upload_revision_pdf(book.id, request, upload(old_pdf), key, draft['versiune'], user, self.db))
        revisions.reset(user.id, book.id, changed['versiune'])
        self.assertEqual(self.db.execute(text('select count(*) from ebookuri_revizii where id_carte = :id'), {'id': book.id}).scalar_one(), 0)

    def test_pdf_only_new_chapter_is_published_atomically(self):
        marker = uuid.uuid4().hex[:16]
        user = Utilizatori(nume_utilizator='test_' + marker, email=marker + '@example.test',
                           parola_hash='placeholder', rol='cititor', stare_cont='activ')
        self.db.add(user); self.db.flush()
        studio = CreatorStudio(self.db)
        book = studio.create_draft(user.id, 'Carte ' + marker, '')
        chapter = StudioChapters(self.db).save(user.id, book.id, 1, 'Capitol', 'Text')
        studio.publish_draft(user.id, book.id)
        revisions = BookRevisions(self.db)
        draft = revisions.open(user.id, book.id)
        new_key = str(uuid.uuid4())
        payload = {'versiune': draft['versiune'], 'titlu': draft['titlu'], 'descriere': '', 'capitole': [
            {'id': chapter.id, 'titlu': 'Capitol', 'continut': 'Text', 'format_continut': 'text'},
            {'id': None, 'cheie_noua': new_key, 'numar': 2, 'titlu': 'PDF', 'continut': '', 'format_continut': 'text'}]}
        saved = revisions.save(user.id, book.id, payload)
        pdf = b'%PDF-1.7\nnew chapter\n%%EOF'
        updated = asyncio.run(upload_revision_pdf(book.id, SimpleNamespace(headers={}),
            UploadFile(file=io.BytesIO(pdf), filename='ebook.pdf'), f'n:{new_key}', saved['versiune'], user, self.db))
        payload['versiune'] = updated['versiune']
        saved = revisions.save(user.id, book.id, payload)
        revisions.publish(user.id, book.id, saved['versiune'])
        new_id = self.db.execute(text('select id from capitole where id_carte = :id and numar_capitol = 2'), {'id': book.id}).scalar_one()
        self.assertEqual(download_pdf(new_id, SimpleNamespace(cookies={}), self.db).body, pdf)
