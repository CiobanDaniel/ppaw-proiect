import os
import unittest
import uuid

from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.crud import DATABASE_URL
from backend.models import Plati, TranzactiiPuncte, Utilizatori
from backend.services.point_purchases import purchase_points


@unittest.skipUnless(os.getenv('PPAW_TEST_POSTGRES') == '1', 'Test PostgreSQL opțional')
class PointPurchaseTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(DATABASE_URL, connect_args={'connect_timeout': 3})
        self.connection = self.engine.connect(); self.transaction = self.connection.begin()
        self.db = Session(bind=self.connection, join_transaction_mode='create_savepoint', autoflush=False)

    def tearDown(self):
        self.db.close(); self.transaction.rollback(); self.connection.close(); self.engine.dispose()

    def test_purchase_is_atomic_and_idempotent(self):
        marker = uuid.uuid4().hex[:16]
        user = Utilizatori(nume_utilizator='buyer_' + marker, email=marker + '@example.test',
                           parola_hash='placeholder', rol='cititor', stare_cont='activ', puncte=0)
        self.db.add(user); self.db.flush()
        key = str(uuid.uuid4())
        first = purchase_points(self.db, user.id, 100, key)
        second = purchase_points(self.db, user.id, 100, key)
        self.assertEqual(first['puncte'], 100)
        self.assertTrue(second['repetata'])
        self.assertEqual(second['id_plata'], first['id_plata'])
        payment = self.db.get(Plati, first['id_plata'])
        self.assertEqual(payment.suma_reala, Decimal('10.00'))
        self.assertEqual(self.db.query(TranzactiiPuncte).filter_by(id_referinta=payment.id, tip_referinta='plata').count(), 1)
        with self.assertRaises(HTTPException):
            purchase_points(self.db, user.id, 500, key)
