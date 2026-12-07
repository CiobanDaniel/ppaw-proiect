import unittest
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock
from unittest.mock import patch

from fastapi import HTTPException

from backend.access_sessions import AccessSessionService
from backend.authentication import authenticate_user, hash_password
from backend.account_router import require_user


class AccountTests(unittest.TestCase):
    def test_authentication_rejects_ambiguous_identifier(self):
        db = MagicMock()
        db.query.return_value.filter.return_value.limit.return_value.all.return_value = [object(), object()]
        self.assertIsNone(authenticate_user(db, 'same@example.test', 'some password'))
        db.commit.assert_not_called()

    def test_authentication_rejects_wrong_password(self):
        db = MagicMock()
        user = SimpleNamespace(parola_hash=hash_password('correct password'))
        db.query.return_value.filter.return_value.limit.return_value.all.return_value = [user]
        self.assertIsNone(authenticate_user(db, 'reader', 'wrong password'))
        db.commit.assert_not_called()

    def test_login_rotates_guest_token_and_preserves_session(self):
        db = MagicMock()
        session = SimpleNamespace(revocata_la=None, expira_la=datetime.now(UTC) + timedelta(days=1),
                                  id_utilizator=None, token_hash='old')
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = session
        service = AccessSessionService(db)
        token = service.authenticate_session('old-token', 7)
        self.assertEqual(session.id_utilizator, 7)
        self.assertEqual(session.token_hash, service._hash_token(token))
        self.assertNotEqual(token, 'old-token')
        db.add.assert_not_called()
        db.commit.assert_called_once()

    def test_switching_accounts_revokes_previous_session(self):
        db = MagicMock()
        old = SimpleNamespace(revocata_la=None, expira_la=datetime.now(UTC) + timedelta(days=1),
                              id_utilizator=1)
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = old
        AccessSessionService(db).authenticate_session('old-token', 2)
        self.assertIsNotNone(old.revocata_la)
        self.assertEqual(db.add.call_args.args[0].id_utilizator, 2)

    @patch('backend.account_router.AccessSessionService')
    def test_protected_account_route_rejects_missing_session(self, sessions):
        sessions.return_value.get_active_session.return_value = None
        db = MagicMock()
        db.query.return_value.filter.return_value.first.return_value = None
        with self.assertRaises(HTTPException) as exc:
            require_user(SimpleNamespace(cookies={}), db)
        self.assertEqual(exc.exception.status_code, 401)


if __name__ == '__main__':
    unittest.main()
