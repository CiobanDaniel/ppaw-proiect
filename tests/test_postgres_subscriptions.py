import os
import unittest
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.crud import DATABASE_URL, PlatiAccessor
from backend.models import IstoricAbonamente, NiveleAbonament, Plati, Utilizatori
from backend.services.subscriptions import activate_subscription


@unittest.skipUnless(os.getenv('PPAW_TEST_POSTGRES') == '1', 'Test PostgreSQL opțional')
class SubscriptionWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(DATABASE_URL, connect_args={'connect_timeout': 3})
        self.connection = self.engine.connect(); self.transaction = self.connection.begin()
        self.db = Session(bind=self.connection, join_transaction_mode='create_savepoint', autoflush=False)

    def tearDown(self):
        self.db.close(); self.transaction.rollback(); self.connection.close(); self.engine.dispose()

    def test_activation_idempotency_expiry_and_refund(self):
        marker = uuid.uuid4().hex[:16]
        user = Utilizatori(nume_utilizator='sub_' + marker, email=marker + '@example.test',
                           parola_hash='placeholder', rol='cititor', stare_cont='activ', puncte=0)
        level = NiveleAbonament(nume='Plan ' + marker, pret_real=Decimal('12.00'))
        self.db.add_all([user, level]); self.db.flush()
        key = str(uuid.uuid4())
        with self.assertRaises(HTTPException):
            activate_subscription(self.db, user.id, level.id, Decimal('11.00'), key)
        result = activate_subscription(self.db, user.id, level.id, Decimal('12.00'), key)
        self.assertEqual(result['puncte'], 120)
        self.assertTrue(activate_subscription(self.db, user.id, level.id, Decimal('12.00'), key)['repetata'])
        with self.assertRaises(HTTPException):
            activate_subscription(self.db, user.id, level.id, Decimal('12.00'), str(uuid.uuid4()))
        subscription = self.db.get(IstoricAbonamente, result['id'])
        subscription.data_inceput = datetime.now(UTC) - timedelta(days=31)
        subscription.data_sfarsit = datetime.now(UTC) - timedelta(days=1)
        self.db.commit()
        new = activate_subscription(self.db, user.id, level.id, Decimal('12.00'), str(uuid.uuid4()))
        self.assertEqual(user.puncte, 240)
        self.assertEqual(subscription.stare, 'expirat')
        new_sub = self.db.get(IstoricAbonamente, new['id'])
        with patch('backend.crud.get_active_admin', return_value=user):
            PlatiAccessor(self.db).anuleaza_plata_si_servicii(new_sub.id_plata, user.id, 'Test')
        self.assertEqual(user.puncte, 120)
        self.assertEqual(new_sub.stare, 'anulat')
        self.assertIsNone(user.id_nivel_curent)
        self.assertEqual(self.db.get(Plati, new_sub.id_plata).stare, 'rambursat')
