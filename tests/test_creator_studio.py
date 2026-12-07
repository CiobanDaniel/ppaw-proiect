import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from pydantic import ValidationError

from backend.creator_router import DraftData, create_draft
from backend.crud import AdminOperationError
from backend.models import ProfilAutor
from backend.services.creator_studio import CreatorStudio


class CreatorStudioTests(unittest.TestCase):
    def test_request_cannot_supply_another_author(self):
        with self.assertRaises(ValidationError):
            DraftData(titlu='Titlu', id_autor=99)

    def test_blank_title_is_rejected(self):
        db = MagicMock()
        with self.assertRaises(AdminOperationError):
            CreatorStudio(db).create_draft(1, '   ', '')
        db.add.assert_not_called()

    def test_suspended_creator_cannot_create_draft(self):
        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = object()
        db.get.return_value = SimpleNamespace(stare_creator='suspendat')
        with self.assertRaises(AdminOperationError):
            CreatorStudio(db).create_draft(1, 'Titlu', '')
        db.commit.assert_not_called()

    def test_first_draft_creates_profile_without_changing_role(self):
        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = object()
        db.query.return_value.filter.return_value.first.return_value = None
        db.get.return_value = None
        book = CreatorStudio(db).create_draft(42, '  Poveste  ', 'Descriere')
        self.assertEqual((book.id_autor, book.titlu, book.stare), (42, 'Poveste', 'ciorna'))
        profile = db.add.call_args_list[0].args[0]
        self.assertIsInstance(profile, ProfilAutor)
        self.assertEqual((profile.id_utilizator, profile.stare_creator), (42, 'nevalidat'))
        db.commit.assert_called_once()

    def test_update_does_not_change_missing_or_foreign_draft(self):
        db = MagicMock()
        db.get.return_value = SimpleNamespace(stare_creator='activ')
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = None
        self.assertIsNone(CreatorStudio(db).update_draft(42, 100, 'Titlu', ''))
        db.commit.assert_not_called()

    def test_publish_requires_a_chapter(self):
        db = MagicMock()
        book_query, profile_query, chapter_query = MagicMock(), MagicMock(), MagicMock()
        db.query.side_effect = [book_query, profile_query, chapter_query]
        book_query.filter.return_value.with_for_update.return_value.first.return_value = SimpleNamespace(titlu='Carte', stare='ciorna')
        profile_query.filter.return_value.with_for_update.return_value.first.return_value = SimpleNamespace(stare_creator='nevalidat')
        chapter_query.filter.return_value.order_by.return_value.with_for_update.return_value.all.return_value = []
        with self.assertRaises(AdminOperationError):
            CreatorStudio(db).publish_draft(1, 2)
        db.commit.assert_not_called()

    def test_publish_sets_book_chapters_and_creator_atomically(self):
        db = MagicMock()
        book_query, profile_query, chapter_query, image_query, ebook_query = MagicMock(), MagicMock(), MagicMock(), MagicMock(), MagicMock()
        db.query.side_effect = [book_query, profile_query, chapter_query, image_query, ebook_query, MagicMock(), MagicMock()]
        book = SimpleNamespace(titlu='Carte', stare='ciorna')
        profile = SimpleNamespace(stare_creator='nevalidat', data_activarii=None, ultima_publicare_la=None)
        chapter = SimpleNamespace(id=3, titlu='Capitol', continut='Text', stare='ciorna')
        book_query.filter.return_value.with_for_update.return_value.first.return_value = book
        profile_query.filter.return_value.with_for_update.return_value.first.return_value = profile
        chapter_query.filter.return_value.order_by.return_value.with_for_update.return_value.all.return_value = [chapter]
        image_query.filter.return_value.distinct.return_value.all.return_value = []
        ebook_query.filter.return_value.all.return_value = []
        self.assertIs(CreatorStudio(db).publish_draft(1, 2), book)
        self.assertEqual((book.stare, chapter.stare, profile.stare_creator), ('publicat', 'publicat', 'activ'))
        self.assertIsNotNone(profile.ultima_publicare_la)
        db.commit.assert_called_once()

    def test_publish_cannot_access_another_authors_book(self):
        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = None
        self.assertIsNone(CreatorStudio(db).publish_draft(1, 99))
        db.commit.assert_not_called()

    def test_book_with_pdf_only_can_be_published(self):
        db = MagicMock()
        book_query, profile_query, chapter_query, image_query, ebook_query = [MagicMock() for _ in range(5)]
        db.query.side_effect = [book_query, profile_query, chapter_query, image_query, ebook_query, MagicMock(), MagicMock()]
        book = SimpleNamespace(titlu='Carte', stare='ciorna')
        profile = SimpleNamespace(stare_creator='nevalidat', data_activarii=None, ultima_publicare_la=None)
        chapter = SimpleNamespace(id=3, titlu='Ebook', continut='', stare='ciorna')
        book_query.filter.return_value.with_for_update.return_value.first.return_value = book
        profile_query.filter.return_value.with_for_update.return_value.first.return_value = profile
        chapter_query.filter.return_value.order_by.return_value.with_for_update.return_value.all.return_value = [chapter]
        image_query.filter.return_value.distinct.return_value.all.return_value = []
        ebook_query.filter.return_value.all.return_value = [(3,)]
        CreatorStudio(db).publish_draft(1, 2)
        self.assertEqual((book.stare, chapter.stare), ('publicat', 'publicat'))


if __name__ == '__main__':
    unittest.main()
