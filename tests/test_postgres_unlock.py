import os
import unittest
import uuid
from decimal import Decimal
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.chapter_ebooks import download_pdf
from backend.chapter_epubs import download_epub
from backend.chapter_images import get_image
from backend.chapter_videos import stream_video
from backend.crud import DATABASE_URL
from backend.models import DeblocariCapitole, EbookCapitol, EpubCapitol, ImaginiCapitol, TranzactiiPuncte, Utilizatori, VenituriAutori, VideoCapitol
from backend.services.chapter_access import can_access, unlock_chapter
from backend.services.point_revenue import refund_chapter
from backend.services.creator_studio import CreatorStudio
from backend.services.studio_chapters import StudioChapters
from tests.test_chapter_epubs import make_epub


@unittest.skipUnless(os.getenv('PPAW_TEST_POSTGRES') == '1', 'Test PostgreSQL opțional')
class UnlockWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(DATABASE_URL, connect_args={'connect_timeout': 3})
        self.connection = self.engine.connect(); self.transaction = self.connection.begin()
        self.db = Session(bind=self.connection, join_transaction_mode='create_savepoint', autoflush=False)

    def tearDown(self):
        self.db.close(); self.transaction.rollback(); self.connection.close(); self.engine.dispose()

    def test_paid_access_is_atomic_idempotent_and_shared_by_media(self):
        marker = uuid.uuid4().hex[:16]
        author = Utilizatori(nume_utilizator='author_' + marker, email='a' + marker + '@example.test',
                             parola_hash='placeholder', rol='cititor', stare_cont='activ')
        reader = Utilizatori(nume_utilizator='reader_' + marker, email='r' + marker + '@example.test',
                             parola_hash='placeholder', rol='cititor', stare_cont='activ', puncte=30)
        self.db.add_all([author, reader]); self.db.flush()
        studio = CreatorStudio(self.db)
        book = studio.create_draft(author.id, 'Carte ' + marker, '')
        chapter = StudioChapters(self.db).save(author.id, book.id, 1, 'Capitol', 'Text')
        pdf, video, image, epub = b'%PDF-1.7\n%%EOF', b'\x00\x00\x00\x18ftypisomVIDEO', b'\x89PNG\r\n\x1a\nimg', make_epub()
        picture = ImaginiCapitol(id_capitol=chapter.id, pozitie=1, tip_mime='image/png', date=image, text_alternativ='')
        self.db.add_all([EbookCapitol(id_capitol=chapter.id, dimensiune=len(pdf), date=pdf),
                         VideoCapitol(id_capitol=chapter.id, dimensiune=len(video), date=video),
                         EpubCapitol(id_capitol=chapter.id, dimensiune=len(epub), date=epub), picture])
        self.db.flush(); studio.publish_draft(author.id, book.id)
        chapter.este_gratuit = False; chapter.cost_puncte = 20; self.db.commit()
        request = SimpleNamespace(cookies={'ppaw_access': 'token'}, headers={})
        with patch('backend.services.chapter_access.AccessSessionService') as access:
            access.return_value.get_active_session.return_value = SimpleNamespace(id_utilizator=reader.id)
            self.assertFalse(can_access(self.db, request, chapter, book))
            with self.assertRaises(HTTPException):
                download_pdf(chapter.id, request, self.db)
            with self.assertRaises(HTTPException):
                download_epub(chapter.id, request, self.db)
            with self.assertRaises(HTTPException):
                unlock_chapter(self.db, reader.id, chapter.id, 19)
            self.assertEqual(reader.puncte, 30)
            result = unlock_chapter(self.db, reader.id, chapter.id, 20)
            self.assertEqual(result['puncte'], 10)
            self.assertTrue(unlock_chapter(self.db, reader.id, chapter.id, 20)['deja_disponibil'])
            self.assertEqual(reader.puncte, 10)
            self.assertTrue(can_access(self.db, request, chapter, book))
            self.assertEqual(download_pdf(chapter.id, request, self.db).body, pdf)
            self.assertEqual(download_epub(chapter.id, request, self.db).body, epub)
            self.assertEqual(stream_video(chapter.id, request, self.db).body, video)
            self.assertEqual(get_image(picture.id, request, self.db).body, image)
            self.assertEqual(self.db.query(DeblocariCapitole).filter_by(id_utilizator=reader.id, id_capitol=chapter.id).count(), 1)
            self.assertEqual(self.db.query(TranzactiiPuncte).filter_by(id_utilizator=reader.id, id_referinta=chapter.id, tip_referinta='capitol').count(), 1)
            revenue = self.db.query(VenituriAutori).filter_by(id_autor=author.id).one()
            self.assertEqual(revenue.suma_castigata, Decimal('1.60'))
            self.assertEqual(revenue.comision_platforma, Decimal('0.40'))
            self.assertEqual(refund_chapter(self.db, reader.id, chapter.id)['puncte'], 30)
            self.assertFalse(can_access(self.db, request, chapter, book))
            self.assertTrue(revenue.este_anulat)
            with self.assertRaises(HTTPException):
                refund_chapter(self.db, reader.id, chapter.id)
            unlock_chapter(self.db, reader.id, chapter.id, 20)
            latest = self.db.query(VenituriAutori).filter_by(id_autor=author.id, este_anulat=False).one()
            latest.devine_disponibil_la = datetime.now(UTC) - timedelta(seconds=1)
            self.db.commit()
            with self.assertRaises(HTTPException):
                refund_chapter(self.db, reader.id, chapter.id)
            self.assertEqual(reader.puncte, 10)
